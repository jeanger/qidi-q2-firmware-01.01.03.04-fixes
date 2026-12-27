"""RFID reader of a filament box: Klipper host side.

The work is split in two (see SPEC.md):

- box_rfid_core (Rust) decides: it decodes tags, compares readings, watches
  the time limit and knows whether a reading is active. It does no I/O.
- This file acts: SPI set-up, queries to the MCU, reactor timer, messages and
  storage. It tells the core what happened and carries out what it answers.

Course of a reading:

    start_rfid_read()  one query whose result is ignored, then the timer starts
    _poll()            every 0.3 s one query, until two usable readings were
                       compared, 30 s have passed or the reading was stopped
    _store()           saves material and colours of a recognized tag

One reader serves two slots, but only one reading is active at a time.

Installation: box_rfid_core.abi3.so must be in the same directory. A file
named box_rfid.so must not be there, since Python would load it instead.
"""
import logging

from . import box_rfid_core, bus, multi_color_controller as tables


class BoxRfid:
    """One card reader, that is one [box_rfid <name>] config section."""

    def __init__(self, config):
        self.name = config.get_name()
        self.gcode = config.get_printer().lookup_object("gcode")
        self.session = box_rfid_core.Session()
        self._latest_id = None
        self.timer = None  # (reactor, timer) of the latest reading
        self.spi = bus.MCU_SPI_from_config(
            config, 0, default_speed=5000000, share_type="spi_cs")
        self.mcu = self.spi.get_mcu()
        self.oid = self.mcu.create_oid()
        # The query command exists only after the MCU configuration is known.
        self.query = None
        # Sent only when the MCU is restarted (SPEC.md section 3).
        self.mcu.add_config_cmd(
            "query_fm17550 oid=%d rest_ticks=0" % self.oid, on_restart=True)
        self.mcu.add_config_cmd(
            "config_fm17550 oid=%d spi_oid=%d" % (self.oid, self.spi.get_oid()))
        self.mcu.register_config_callback(self._build_config)

    def _build_config(self):
        """Look up the MCU command that reads a card (config callback)."""
        self.query = self.mcu.lookup_query_command(
            "fm17550_read_card_cb oid=%c",
            "fm17550_read_card_return oid=%c status=%c data=%*s",
            oid=self.oid, cq=self.spi.get_command_queue())

    def start_rfid_read(self, stepper):
        """Start reading for the slot of stepper; do not wait for a tag.

        A reading that is still active ends with a message for its own slot.

        send() waits for the MCU, and other host code can run meanwhile. It may
        stop this reading or start another one. The core therefore gives every
        reading an id and ignores events that carry an outdated one.
        """
        reactor = stepper.reactor
        self._drop_timer()
        try:
            reading, message = self.session.start(
                stepper.stepper_label, stepper.stepper_name,
                reactor.monotonic())
            self._latest_id = reading
            self._report(message)
            # The result of the first query is ignored on purpose (SPEC.md 4.1).
            self._send(reading)
            active = self.session.started(reading, reactor.monotonic())
        except box_rfid_core.CoreError as error:
            self._core_failed(error)
            return
        if active:
            # stepper and id are bound to this timer, so a late callback can
            # never store its result for another slot.
            self.timer = (reactor, reactor.register_timer(
                lambda eventtime: self._poll(stepper, reading, eventtime),
                reactor.NOW))

    def _send(self, reading):
        try:
            return self.query.send([self.oid])
        except Exception:
            # send() may have yielded to a new start, even for the same slot.
            if reading == self._latest_id:
                try:
                    self.session.stop()  # Discard the normal stop message.
                    self._drop_timer()
                except Exception:
                    logging.exception("%s: RFID query cleanup failed", self.name)
            raise

    def stop_read(self):
        """End the active reading with a message; do nothing without one."""
        self._drop_timer()
        try:
            message = self.session.stop()
        except box_rfid_core.CoreError as error:
            self._core_failed(error)
            return
        self._report(message)

    def _core_failed(self, error):
        """Clean up after an internal error of the core (a caught Rust panic).

        The core has already ended the reading. Communication errors raised by
        send() do not come here: they are passed on to the host unchanged.
        """
        self._drop_timer()
        logging.error("%s: internal error in box_rfid_core, reading ended,"
                      " nothing stored: %s", self.name, error)

    def _drop_timer(self):
        if self.timer is not None:
            reactor, timer = self.timer
            self.timer = None
            reactor.unregister_timer(timer)

    def _report(self, message):
        if message is not None:
            self.gcode.respond_info(message)

    def _poll(self, stepper, reading, eventtime):
        """Timer callback. Returns the time of the next call or NEVER."""
        try:
            actions = self.session.poll(reading, eventtime)
            if actions.query:
                data = _usable_data(self._send(reading))
                # eventtime, not the present time: the poll interval counts
                # from the entry into this callback (SPEC.md 4.3).
                actions = self.session.reading(reading, eventtime, data)
        except box_rfid_core.CoreError as error:
            self._core_failed(error)
            return stepper.reactor.NEVER
        self._report(actions.message)
        self._store(stepper, actions)
        if actions.next_poll is not None:
            return actions.next_poll
        return stepper.reactor.NEVER

    def _store(self, stepper, actions):
        """Save material and colours, if the core returned a recognized tag."""
        if actions.new_tag is not None:
            material, colors = actions.new_tag
        elif actions.old_tag is not None:
            code, color = actions.old_tag
            # Old tags hold only codes. The tables of the installed
            # multi_color_controller translate them; do not copy them here.
            material = tables.LEGACY_RFID_FILAMENT_ID_MAP.get(
                code, tables.DEFAULT_RFID_FILAMENT_ID)
            colors = [tables.LEGACY_RFID_COLOR_MAP.get(
                color, tables.DEFAULT_RFID_COLOR).replace("#", "")]
        else:
            return
        save = stepper.box_extras.save_variable
        save("filament_%s" % stepper.stepper_name, material)
        save("color_%s" % stepper.stepper_name, colors)


def _usable_data(params):
    """Return the tag data of a query response as bytes.

    None means that there is no usable data, so polling goes on. b"" stands for
    invalid data, which the core reports as an unrecognized tag. Only bytes and
    lists of integers from 0 to 255 are valid.
    """
    if params["status"] != 1:
        return None
    data = params["data"]
    if isinstance(data, bytes):
        return data
    # "type(...) is int" also rejects bool, which isinstance would accept.
    if isinstance(data, list) and all(
            type(value) is int and 0 <= value <= 255 for value in data):
        return bytes(data)
    return b""


def load_config_prefix(config):
    """Entry point: Klipper calls this for each [box_rfid <name>] section."""
    return BoxRfid(config)
