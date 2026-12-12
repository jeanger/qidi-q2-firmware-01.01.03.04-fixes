# F06 — Network integration and local hardening

makerbase-mac.service repeatedly executes /root/.set_mac.sh. Changing Ethernet MAC addresses after DHCP initialization are independently reported for 01.01.02.04 in https://github.com/QIDITECH/QIDI_Q2/issues/28. On the audited 01.01.03.04 device the vendor script and service were inspected, but a wired DHCP reproduction was not performed. Local service disabled and persistent .link policy installed. Ethernet had no carrier during validation; wired end-to-end testing outstanding. Prefer a unique locally administered unicast MAC if needed.

LAN-mode database setting changed to 1 through native Moonraker interface. MQTT disappeared immediately but reappeared after reboot to us-mqtt.qidimaker.com:8883. This is an observed inconsistency, not proof of exfiltration. Persisted setting and startup ordering need investigation.

Local mitigations: disabled network ADB TCP access and unused remote-access/VPN services (QIDILink-client, xl2tpd, openvpn, strongswan-starter; frpc already disabled), restricted root SSH login and X11 forwarding. USB ADB untested. Use separate network segment and router firewall, including IPv6; cloud features and updates may be affected. Preserve working access path before changing SSH or network services.

The packaged MAC helper generates and persists a random locally administered unicast address; it does not reuse the audited printer's address or claim global uniqueness. The remote-services helper changes enable state for a later reboot rather than disconnecting live tunnels. Confirm the services are also inactive after reboot. See [network workarounds](../patches/host/network-filesystem.md#adb-and-remote-services).
