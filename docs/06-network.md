# F06 — Network integration and local hardening

makerbase-mac.service repeatedly executes /root/.set_mac.sh. Changing Ethernet MAC addresses are reported in https://github.com/QIDITECH/QIDI_Q2/issues/28. Local service disabled and persistent .link policy installed. Ethernet had no carrier during validation; wired end-to-end testing outstanding. Prefer a unique locally administered unicast MAC if needed.

LAN-mode database setting changed to 1 through native Moonraker interface. MQTT disappeared immediately but reappeared after reboot to us-mqtt.qidimaker.com:8883. This is an observed inconsistency, not proof of exfiltration. Persisted setting and startup ordering need investigation.

Local mitigations: disabled network ADB TCP access and unused remote-access/VPN services (QIDILink-client, xl2tpd, openvpn, strongswan-starter; frpc already disabled), restricted root SSH login and X11 forwarding. USB ADB untested. Use separate network segment and router firewall, including IPv6; cloud features and updates may be affected. Preserve working access path before changing SSH or network services.
