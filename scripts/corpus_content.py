"""Source text for the sample corpus.

All documents below are ORIGINAL text written for this project and describe
FICTIONAL products ("NetEdge R500" router, "SwitchCore S300" switch,
"AirLink W20" access point). Commands, alarm codes and error strings are
invented for the sample and do not document any real vendor's equipment.
The corpus is released under CC0-1.0 (see data/README.md).

Structure: each doc has an id, title, format, metadata and a list of
sections. A section is (heading_path, body). heading_path has one entry for
an H2 section or two entries for an H3 subsection under an H2.
"""

DOCS = [
    {
        "id": "r500-alarm-reference",
        "title": "NetEdge R500 Alarm Reference",
        "format": "pdf",
        "product": "netedge_r500",
        "version": "2.0",
        "document_type": "reference",
        "published_at": "2026-03-02",
        "updated_at": "2026-05-11",
        "sections": [
            (["Alarm Severity Levels"],
             "The R500 classifies every alarm as critical, major, minor or warning. Critical alarms indicate a "
             "service outage and trigger an SNMP trap and a syslog message at level 2. Major alarms indicate "
             "degraded service that will likely become an outage if ignored. Minor alarms and warnings are "
             "informational and are cleared automatically when the condition stops. Use the command "
             "'show alarms active' to list current alarms and 'show alarms history' to review cleared ones."),
            (["Alarm Catalogue", "ALM-1001 Link Down"],
             "Severity: major. Raised when an interface that is administratively up loses carrier for more than "
             "two seconds. Typical causes are a disconnected or damaged cable, a failed transceiver, the remote "
             "device rebooting, or an optic receiving light below its sensitivity. Check the interface with "
             "'show interface <name> transceiver' and compare the receive power against the module datasheet. "
             "The alarm clears when carrier is stable for ten seconds."),
            (["Alarm Catalogue", "ALM-1007 CRC Error Threshold Exceeded"],
             "Severity: minor. Raised when the frame check sequence error counter on an interface increases by "
             "more than 100 errors in a five minute window. CRC errors mean frames arrived corrupted, which is "
             "nearly always a physical layer issue: dirty fibre connectors, a marginal copper run, electrical "
             "interference, or a duplex mismatch on copper links. Frames with bad CRC are discarded, so users "
             "experience this as intermittent packet loss and retransmissions."),
            (["Alarm Catalogue", "ALM-2003 BGP Session Flap"],
             "Severity: major. Raised when a BGP neighbor leaves the Established state more than three times in "
             "ten minutes. Repeated session resets withdraw and re-advertise routes, which causes traffic "
             "blackholing and high CPU on both peers. Common reasons include hold timer expiry over a congested "
             "or lossy link, MTU problems that drop large UPDATE messages, and maximum-prefix limits being "
             "exceeded. See the BGP configuration guide for timer and session-state troubleshooting."),
            (["Alarm Catalogue", "ALM-3010 Power Supply Degraded"],
             "Severity: major. Raised when one of the two redundant power supply units reports an input voltage "
             "outside tolerance, a failed fan, or an output fault. The router keeps running on the remaining "
             "unit but is no longer protected against a second failure. Verify the feed with 'show environment "
             "power', reseat the unit, and replace it if the alarm persists. The PSU is hot-swappable."),
            (["Alarm Catalogue", "ALM-4002 High CPU Utilization"],
             "Severity: warning, escalating to major after fifteen minutes. Raised when five minute average "
             "control plane CPU exceeds 85 percent. Sustained high CPU slows routing protocol processing and "
             "can cause neighbors to time out. Identify the busiest processes with 'show processes cpu sorted'. "
             "Frequent causes are route churn, excessive logging to the console, and traffic punted to the CPU "
             "because of IP options or TTL expiry."),
        ],
    },
    {
        "id": "r500-packet-loss-troubleshooting",
        "title": "NetEdge R500 Packet Loss Troubleshooting Guide",
        "format": "pdf",
        "product": "netedge_r500",
        "version": "2.0",
        "document_type": "troubleshooting_guide",
        "published_at": "2026-02-10",
        "updated_at": "2026-04-22",
        "sections": [
            (["Overview"],
             "Packet loss shows up as slow applications, choppy voice, failed file transfers and TCP "
             "retransmissions. Loss that comes and goes is harder to diagnose than a hard outage because the "
             "fault may not be present while you are looking. Work from the physical layer upward, record "
             "counters before and after each test, and correlate loss with time of day and traffic volume."),
            (["Physical Layer Checks"],
             "Start with interface error counters. Rising input errors, CRC errors or runts point to cabling, "
             "connectors or optics. For fibre, clean both ends and check that receive power is within the "
             "module's range; a reading close to the minimum sensitivity can cause bursts of loss when "
             "temperature changes. For copper, test the run with a cable certifier and replace patch leads. "
             "Errors on only one direction usually identify which end is faulty."),
            (["Duplex Mismatch"],
             "When one side of a copper link negotiates full duplex and the other is forced to half duplex, the "
             "link stays up but performance collapses under load. The half duplex side reports late collisions "
             "and the full duplex side reports CRC errors and runts. Always configure both ends the same way, "
             "preferably both on auto-negotiation. Check the negotiated result with 'show interface <name> "
             "status'."),
            (["Interface Congestion and Output Drops"],
             "If error counters are clean but the output drops counter rises, the interface is congested: more "
             "traffic is arriving than the egress link can send and the queue overflows. This is intermittent "
             "by nature and peaks at busy hours. Confirm with utilization graphs. Remedies include upgrading the "
             "link, applying a QoS policy that protects critical traffic, or enabling fair queuing. Microbursts "
             "can overflow buffers even when average utilization looks low."),
            (["MTU and Fragmentation"],
             "An MTU mismatch along a path causes large packets to be dropped while small packets such as ping "
             "succeed, so the network appears healthy but some applications hang. Test with "
             "'ping <dest> size 1472 df-bit' and reduce the size until it passes. Tunnels such as GRE and IPsec "
             "add overhead and lower the usable MTU. Blocked ICMP 'fragmentation needed' messages break path MTU "
             "discovery."),
            (["Collecting Diagnostics"],
             "Before opening a support case, capture 'show tech-support', interface counters taken twice one "
             "minute apart, the active alarm list, and a timestamped description of when loss was observed. "
             "A packet capture on both sides of the suspected segment is the fastest way to prove where packets "
             "disappear."),
        ],
    },
    {
        "id": "r500-bgp-configuration",
        "title": "NetEdge R500 BGP Configuration and Troubleshooting",
        "format": "md",
        "product": "netedge_r500",
        "version": "2.0",
        "document_type": "configuration_guide",
        "published_at": "2026-01-15",
        "updated_at": "2026-02-01",
        "sections": [
            (["Configuring a BGP Neighbor"],
             "Enable BGP by setting the local autonomous system with the configuration key 'bgp.local_as'. Each "
             "peer is defined under 'bgp.neighbor.<address>' with at least 'remote_as' and 'update_source'. "
             "For eBGP peers that are not directly connected, set 'ebgp_multihop' to the number of hops. Apply "
             "the change with 'commit' and verify with 'show bgp summary', which lists every neighbor, its "
             "state and the number of prefixes received."),
            (["Route Filtering with Prefix Lists"],
             "Never accept or advertise routes without a policy. Create a prefix list with "
             "'policy.prefix_list.<name>' entries and attach it to a neighbor with 'import_policy' and "
             "'export_policy'. Protect the router from a peer sending a full table by setting "
             "'maximum_prefix'; when the limit is exceeded the session is torn down and alarm ALM-2003 may be "
             "raised if it keeps reconnecting."),
            (["BGP Timers"],
             "The default keepalive interval is 30 seconds and the hold time is 90 seconds. If no keepalive or "
             "UPDATE arrives before the hold time expires the session is reset with a 'hold timer expired' "
             "notification. Lower timers speed up failure detection but increase the risk of false resets on a "
             "busy link; consider BFD for fast detection instead. Timers are negotiated: the lower hold time of "
             "the two peers is used."),
            (["Troubleshooting BGP Session States"],
             "A session that stays in Idle usually means the neighbor address is unreachable or the "
             "configuration is incomplete. Active means the router is trying to open a TCP connection on port "
             "179 and failing, often because of an ACL, a firewall or a wrong update source. OpenSent or "
             "OpenConfirm that never reaches Established indicates a parameter mismatch such as the wrong "
             "remote AS number or an authentication password mismatch. Check 'show bgp neighbor <address>' for "
             "the last error."),
            (["Graceful Restart"],
             "Graceful restart lets a peer keep forwarding using stale routes while the BGP process restarts, "
             "for example during a supervisor switchover or software upgrade. Enable it on both peers with "
             "'bgp.graceful_restart = true'. The restart time defaults to 120 seconds; stale routes are removed "
             "if the session does not re-establish in that window."),
        ],
    },
    {
        "id": "r500-ospf-guide",
        "title": "NetEdge R500 OSPF Design and Troubleshooting",
        "format": "html",
        "product": "netedge_r500",
        "version": "2.0",
        "document_type": "configuration_guide",
        "published_at": "2026-01-20",
        "updated_at": "2026-03-05",
        "sections": [
            (["Area Design"],
             "OSPF divides a network into areas connected to a backbone, area 0. Every non-backbone area must "
             "touch area 0 directly or through a virtual link. Keeping areas small limits how far a topology "
             "change floods and reduces the shortest path first calculation load. Use stub or totally stubby "
             "areas at the edge to keep external routes out of small branch routers."),
            (["Neighbor Adjacency States"],
             "Two routers move through Down, Init, 2-Way, ExStart, Exchange, Loading and Full. On broadcast "
             "segments only the designated router and backup designated router become Full with every other "
             "router; the rest remain in 2-Way with each other, which is normal. Use 'show ospf neighbor' to "
             "see the state of each adjacency and the dead timer countdown."),
            (["Common Adjacency Failures"],
             "If neighbors never appear, the hello and dead intervals, area ID, subnet mask, authentication "
             "type or key, or stub flag differ between the two interfaces; all of these must match. A neighbor "
             "stuck in ExStart or Exchange almost always means an interface MTU mismatch, because database "
             "description packets larger than the peer's MTU are discarded. Set the same MTU on both ends rather "
             "than disabling the MTU check."),
            (["LSA Types"],
             "Router LSAs (type 1) and network LSAs (type 2) describe topology inside an area. Summary LSAs "
             "(type 3) carry inter-area prefixes created by area border routers. Type 4 identifies an "
             "autonomous system boundary router, and type 5 carries external routes redistributed into OSPF. "
             "Type 7 is used for external routes inside a not-so-stubby area and is translated to type 5 at the "
             "border."),
            (["Route Summarization"],
             "Summarize at area border routers with 'ospf.area.<id>.range' so that a single prefix represents "
             "many internal subnets. Summarization shrinks routing tables and hides flapping links inside the "
             "area from the rest of the network. Make sure the summary does not cover addresses that live in "
             "another area, otherwise traffic may be blackholed."),
        ],
    },
    {
        "id": "r500-firmware-upgrade-v1-2",
        "title": "NetEdge R500 Firmware Upgrade Procedure (Release 1.2)",
        "format": "md",
        "product": "netedge_r500",
        "version": "1.2",
        "document_type": "procedure",
        "published_at": "2025-06-01",
        "updated_at": "2025-06-01",
        "sections": [
            (["Prerequisites"],
             "Release 1.2 upgrades are performed over TFTP. Confirm that at least 64 MB of flash is free with "
             "'show flash', save the running configuration, and schedule a maintenance window because the "
             "router reboots and forwarding stops for about four minutes."),
            (["Upgrade Procedure"],
             "Copy the image from the TFTP server with 'system upgrade tftp <server> <image-file>'. The router "
             "verifies the checksum, writes the image to the single boot partition and asks for confirmation "
             "before rebooting. After the reload, run 'show version' to confirm the new release."),
            (["Rollback"],
             "Release 1.2 has a single boot partition, so rolling back means reinstalling the previous image "
             "over TFTP with the same command. Keep a copy of the old image on the TFTP server before you "
             "begin."),
            (["Error Messages During Upgrade"],
             "ERR_TFTP_TIMEOUT means the router could not reach the TFTP server or UDP port 69 is blocked. "
             "ERR_CHECKSUM means the file was corrupted in transfer; download it again."),
        ],
    },
    {
        "id": "r500-firmware-upgrade-v2-0",
        "title": "NetEdge R500 Firmware Upgrade Procedure (Release 2.0)",
        "format": "md",
        "product": "netedge_r500",
        "version": "2.0",
        "document_type": "procedure",
        "published_at": "2026-02-15",
        "updated_at": "2026-02-15",
        "sections": [
            (["Prerequisites"],
             "Release 2.0 uses signed images and an A/B dual partition layout. You need an SCP or HTTPS server "
             "reachable from the management interface, at least 256 MB free on the inactive partition, and a "
             "current configuration backup. Upgrades from 1.x must first move to 1.8 before installing 2.0."),
            (["Upgrade Procedure"],
             "Install the image to the standby partition with 'system firmware install scp://<server>/<image>'. "
             "The router validates the signature, writes the inactive partition and marks it for the next boot. "
             "Activate with 'system firmware activate' during the maintenance window; forwarding stops for "
             "under ninety seconds while the router reboots into the new partition."),
            (["Rollback"],
             "Because the previous release stays on the other partition, rollback is a single command: "
             "'system firmware rollback' reboots into the previous image. The router also rolls back "
             "automatically if the new image fails its health check three times after booting."),
            (["Error Messages During Upgrade"],
             "ERR_IMG_SIGNATURE means the image signature could not be verified; the file may be corrupt, "
             "truncated, or not an official release. ERR_INSUFFICIENT_FLASH means the inactive partition lacks "
             "space; remove old core dumps with 'system storage cleanup'. ERR_UPGRADE_PATH means you attempted "
             "to skip a required intermediate release."),
        ],
    },
    {
        "id": "s300-vlan-configuration",
        "title": "SwitchCore S300 VLAN Configuration Guide",
        "format": "html",
        "product": "switchcore_s300",
        "version": "3.1",
        "document_type": "configuration_guide",
        "published_at": "2026-01-08",
        "updated_at": "2026-03-19",
        "sections": [
            (["VLAN Basics"],
             "A VLAN is a separate layer 2 broadcast domain on a shared switch. Devices in different VLANs "
             "cannot talk to each other without a router or layer 3 interface. Create a VLAN with "
             "'vlan <id> name <label>'; IDs 1 to 4094 are valid and VLAN 1 is the default that every port "
             "starts in."),
            (["Access and Trunk Ports"],
             "An access port carries one untagged VLAN and connects end devices: 'switchport mode access' and "
             "'switchport access vlan <id>'. A trunk port carries many VLANs between switches using 802.1Q "
             "tags: 'switchport mode trunk' and 'switchport trunk allowed vlan <list>'. Frames on the native "
             "VLAN cross a trunk untagged."),
            (["Native VLAN Mismatch"],
             "If the two ends of a trunk use different native VLANs, untagged frames leave one switch in one "
             "VLAN and arrive in a different VLAN on the other, silently merging two broadcast domains. The "
             "S300 logs %CDP-4-NATIVE_VLAN_MISMATCH when it detects this. Set 'switchport trunk native vlan' to "
             "the same value on both ends, and avoid using VLAN 1 as the native VLAN."),
            (["Inter-VLAN Routing with SVIs"],
             "To route between VLANs on the S300, create a switched virtual interface with 'interface vlan "
             "<id>', assign it an IP address and enable 'ip routing' globally. Hosts in each VLAN use the SVI "
             "address as their default gateway. An SVI stays down unless at least one active port in that VLAN "
             "is up."),
            (["VLAN Troubleshooting Checklist"],
             "When a host cannot reach others in its VLAN: confirm the port is in the expected VLAN with "
             "'show vlan brief', confirm the VLAN exists on every switch along the path, verify the VLAN is in "
             "the trunk allowed list, check that the trunk is actually trunking with 'show interface trunk', and "
             "check that the port is not err-disabled or blocked by spanning tree."),
        ],
    },
    {
        "id": "s300-spanning-tree",
        "title": "SwitchCore S300 Spanning Tree Guide",
        "format": "pdf",
        "product": "switchcore_s300",
        "version": "3.1",
        "document_type": "configuration_guide",
        "published_at": "2026-01-08",
        "updated_at": "2026-01-30",
        "sections": [
            (["Port Roles and States"],
             "Spanning tree prevents layer 2 loops by blocking redundant paths. Each port takes a role: root "
             "port toward the root bridge, designated port on each segment, or alternate and backup ports that "
             "stay blocked. In Rapid PVST+ ports are discarding, learning or forwarding."),
            (["Root Bridge Election"],
             "The switch with the lowest bridge ID becomes root. The bridge ID is the priority, configurable in "
             "steps of 4096, plus the MAC address. Leaving priorities at the default 32768 lets the oldest "
             "switch win, which is often a poor choice. Set 'spanning-tree vlan <id> priority 4096' on the "
             "intended core switch and 8192 on its backup."),
            (["BPDU Guard and Root Guard"],
             "BPDU guard shuts a port down if it receives a BPDU, protecting edge ports from someone plugging "
             "in a switch. The port goes to err-disabled state and the switch logs "
             "%SPANTREE-2-BLOCK_BPDUGUARD. Root guard keeps a port designated and blocks it if a superior BPDU "
             "arrives, preventing a rogue switch from becoming root. Enable PortFast and BPDU guard together on "
             "access ports."),
            (["Diagnosing Loops and Broadcast Storms"],
             "A layer 2 loop shows up as every link at full utilization, very high CPU on the switches, MAC "
             "addresses flapping between ports and the whole site becoming unreachable. Find the loop by "
             "looking for MAC flap messages and for ports with rapidly increasing broadcast counters, then shut "
             "one of the looped links. Common causes are an unmanaged switch cabled back to itself or spanning "
             "tree disabled on a port."),
            (["Storm Control"],
             "Storm control limits broadcast, multicast or unknown unicast traffic on a port to a percentage of "
             "bandwidth: 'storm-control broadcast level 5.00'. Excess traffic is dropped, or the port can be "
             "shut with 'storm-control action shutdown'. It contains the damage from a loop but does not "
             "replace spanning tree."),
        ],
    },
    {
        "id": "s300-error-messages",
        "title": "SwitchCore S300 System Message Guide",
        "format": "md",
        "product": "switchcore_s300",
        "version": "3.1",
        "document_type": "reference",
        "published_at": "2026-02-02",
        "updated_at": "2026-04-01",
        "sections": [
            (["%LINK-3-UPDOWN"],
             "Interface changed state to up or down. Occasional messages during maintenance are normal. "
             "Repeated up/down messages for the same port indicate a flapping link: check the cable, the "
             "transceiver, speed and duplex settings, and power saving features on the connected device."),
            (["%PM-4-ERR_DISABLE"],
             "The port manager placed a port in err-disabled state because a protection feature fired. The "
             "message names the cause, for example bpduguard, psecure-violation, link-flap or udld. The port "
             "stays down until it is recovered manually with 'shutdown' then 'no shutdown' or automatically by "
             "errdisable recovery."),
            (["%SW_MATM-4-MACFLAP_NOTIF"],
             "The same MAC address was learned on two different ports in quick succession. This usually means "
             "a layer 2 loop, a misconfigured server NIC team, or a virtual machine moving between hosts. "
             "Investigate the two ports named in the message."),
            (["%PLATFORM-1-TCAM_FULL"],
             "The hardware forwarding table is full and new routes or ACL entries cannot be programmed, so "
             "affected traffic is switched in software or dropped. Reduce ACL size, summarize routes, or change "
             "the TCAM allocation profile with 'sdm prefer' and reload."),
            (["Recovering Err-Disabled Ports"],
             "Enable automatic recovery per cause with 'errdisable recovery cause bpduguard' and set the timer "
             "with 'errdisable recovery interval 300'. Fix the underlying problem first; otherwise the port "
             "will cycle between up and err-disabled. 'show interfaces status err-disabled' lists affected ports "
             "and their reason."),
        ],
    },
    {
        "id": "w20-wireless-troubleshooting",
        "title": "AirLink W20 Wireless Client Troubleshooting",
        "format": "html",
        "product": "airlink_w20",
        "version": "1.4",
        "document_type": "troubleshooting_guide",
        "published_at": "2026-03-12",
        "updated_at": "2026-06-03",
        "sections": [
            (["Client Cannot Associate"],
             "If a laptop or phone cannot join the network at all, check that the SSID is broadcast on the band "
             "the client supports, that the client's security settings match the WLAN (WPA2 versus WPA3), and "
             "that the access point has not reached its client limit. The W20 event log records association "
             "rejects with a reason code."),
            (["Authentication Failures (802.1X and RADIUS)"],
             "For enterprise WLANs the access point relays EAP between client and RADIUS server. 'EAP timeout' "
             "in the log usually means the RADIUS server is unreachable or the shared secret configured on the "
             "AP differs from the server. Rejections after the exchange point to wrong user credentials, an "
             "expired or untrusted server certificate on the client, or a policy rejecting the user group."),
            (["Roaming Problems"],
             "Clients decide when to roam, and many hold on to a weak access point too long. Enable 802.11k and "
             "802.11v to give clients neighbor reports, and 802.11r fast transition to shorten reauthentication. "
             "A minimum RSSI threshold of around -75 dBm can push sticky clients off a distant AP. Voice calls "
             "dropping while walking is the classic symptom of slow roaming."),
            (["Channel Interference and Co-Channel Contention"],
             "Slow wireless with strong signal is often caused by too many access points sharing a channel. "
             "Each AP on the same channel must wait its turn, so throughput drops for everyone. Non-WiFi "
             "interferers such as microwave ovens and wireless cameras also raise the noise floor on 2.4 GHz. "
             "Check channel utilization in the W20 RF dashboard."),
            (["DHCP Failures on Wireless Clients"],
             "A client that associates and authenticates but shows a 169.254 self-assigned address did not get "
             "a DHCP lease. Check that the WLAN maps to the correct VLAN, that the VLAN is allowed on the "
             "switch trunk to the AP, and that the scope has free addresses."),
        ],
    },
    {
        "id": "w20-rf-planning",
        "title": "AirLink W20 RF Planning Guide",
        "format": "pdf",
        "product": "airlink_w20",
        "version": "1.4",
        "document_type": "design_guide",
        "published_at": "2026-03-12",
        "updated_at": "2026-03-12",
        "sections": [
            (["2.4 GHz versus 5 GHz"],
             "The 2.4 GHz band travels further and penetrates walls better but has only three non-overlapping "
             "channels (1, 6 and 11) and more interference. The 5 GHz band offers many more channels and higher "
             "throughput with shorter range. Steer capable clients to 5 GHz with band steering and keep 2.4 GHz "
             "for legacy devices."),
            (["Channel Width Selection"],
             "Wider channels such as 80 MHz increase peak throughput but reduce the number of independent "
             "channels, increasing co-channel contention in dense deployments. Use 20 MHz on 2.4 GHz always, "
             "and 20 or 40 MHz on 5 GHz in high density areas such as lecture halls."),
            (["Transmit Power Tuning"],
             "Running access points at maximum power makes cells overlap heavily and encourages sticky clients "
             "because the client cannot transmit back as strongly as the AP. Reduce transmit power so that "
             "neighboring cells overlap by about 15 to 20 percent at the target signal level."),
            (["Site Survey Procedure"],
             "Perform a predictive survey from floor plans, then a validation survey walking the site with a "
             "survey tool. Measure signal strength, signal to noise ratio and channel overlap, and confirm "
             "coverage of at least -67 dBm for voice."),
        ],
    },
    {
        "id": "dns-dhcp-troubleshooting",
        "title": "DNS and DHCP Troubleshooting Handbook",
        "format": "md",
        "product": "general",
        "version": "1.0",
        "document_type": "troubleshooting_guide",
        "published_at": "2025-11-04",
        "updated_at": "2026-01-12",
        "sections": [
            (["DNS Resolution Failures"],
             "NXDOMAIN means the authoritative server says the name does not exist; check spelling and the "
             "search domain. SERVFAIL means the resolver could not get an answer, often because of a DNSSEC "
             "validation failure or an unreachable authoritative server. A timeout means the client never "
             "reached its configured resolver. Test with 'nslookup' or 'dig' against a specific server to "
             "isolate the failing hop."),
            (["Slow DNS Responses"],
             "Websites that take several seconds to start loading but then load quickly often point to slow "
             "name resolution. Check the round trip time to the resolver, whether the first configured resolver "
             "is down so clients wait for a timeout before trying the second, and whether the cache is too small."),
            (["The DHCP DORA Exchange"],
             "A client obtains an address in four steps: Discover, Offer, Request and Acknowledge. Discover is a "
             "broadcast, so it does not cross a router unless a relay forwards it. A packet capture showing "
             "Discovers with no Offer means the server never heard the request or has no address to give."),
            (["DHCP Pool Exhaustion"],
             "When every address in a scope is leased, new clients receive no offer and fall back to a "
             "link-local 169.254.x.x address. Guest networks with long lease times are the most frequent victims. "
             "Shorten the lease time, enlarge the subnet, or remove stale reservations."),
            (["DHCP Relay"],
             "On a routed network, configure the gateway interface of each client subnet to relay DHCP to the "
             "server, for example 'ip helper-address <server>'. The relay inserts the gateway address so the "
             "server can pick the right scope. A missing or wrong helper address is the most common reason a new "
             "VLAN gets no addresses."),
        ],
    },
    {
        "id": "network-latency-jitter",
        "title": "Latency and Jitter Troubleshooting",
        "format": "html",
        "product": "general",
        "version": "1.0",
        "document_type": "troubleshooting_guide",
        "published_at": "2025-10-20",
        "updated_at": "2026-02-27",
        "sections": [
            (["Latency versus Jitter"],
             "Latency is the time a packet takes to cross the network; jitter is the variation in that time "
             "from packet to packet. Interactive voice and video tolerate a steady delay better than an "
             "unpredictable one. As a guide, keep one-way latency under 150 ms and jitter under 30 ms for "
             "voice calls."),
            (["Measuring with Ping and Traceroute"],
             "Ping measures round trip time and loss to a single destination; run it for several minutes to "
             "see variation. Traceroute shows the hops along the path and where delay is added. A high value at "
             "one intermediate hop that does not carry on to later hops is usually just that router "
             "deprioritising ICMP and is not a real problem."),
            (["Bufferbloat"],
             "Oversized buffers on a congested link let queues grow very long, so latency rises dramatically "
             "when the link is busy, for example during a large upload. Users notice calls breaking up "
             "whenever someone transfers files. Active queue management such as fq_codel or shaping slightly "
             "below the line rate keeps queues short."),
            (["QoS for Voice Traffic"],
             "Mark voice media with DSCP EF (46) and signalling with CS3 (24), and trust those markings at the "
             "network edge. Place EF traffic in a strict priority queue limited to about a third of the link so "
             "it cannot starve other classes. QoS only helps where there is congestion; it cannot fix loss on "
             "an overloaded WAN link that is outside your control."),
            (["Asymmetric Routing"],
             "When traffic leaves by one path and returns by another, stateful firewalls may drop the return "
             "packets and latency measurements become confusing. Compare traceroutes taken from both ends. "
             "Asymmetry is normal on the internet but should be deliberate inside your own network."),
        ],
    },
    {
        "id": "r500-ipsec-vpn-troubleshooting",
        "title": "NetEdge R500 IPsec VPN Troubleshooting",
        "format": "pdf",
        "product": "netedge_r500",
        "version": "2.0",
        "document_type": "troubleshooting_guide",
        "published_at": "2026-04-01",
        "updated_at": "2026-05-20",
        "sections": [
            (["IKE Phase 1 Failures"],
             "Phase 1 builds the IKE security association that protects the negotiation. NO_PROPOSAL_CHOSEN "
             "means the peers share no common combination of encryption, integrity, Diffie-Hellman group and "
             "lifetime. AUTHENTICATION_FAILED means the pre-shared key or certificate does not match. If no "
             "reply is received at all, check that UDP 500 is allowed between the peers."),
            (["IKE Phase 2 Failures"],
             "Phase 2 negotiates the IPsec SAs that carry user traffic. TS_UNACCEPTABLE means the traffic "
             "selectors, also called proxy IDs or encryption domains, differ: each side must list the same local "
             "and remote subnets as mirror images. A PFS group mismatch also prevents phase 2 from completing."),
            (["NAT Traversal"],
             "If either peer sits behind a NAT device, ESP packets cannot be translated and NAT traversal "
             "encapsulates them in UDP 4500. Make sure UDP 4500 is open and that 'ipsec.nat_traversal' is enabled "
             "on the R500. Keepalives every 20 seconds hold the NAT mapping open."),
            (["Tunnel Up but No Traffic"],
             "When the tunnel shows as up but applications fail, check that routing sends the traffic into the "
             "tunnel, that the interesting traffic matches the selectors, and that no ACL or NAT rule changes "
             "the addresses first. Large transfers that stall while small requests work point to MTU: clamp the "
             "TCP MSS to 1360 on the tunnel interface."),
            (["Dead Peer Detection"],
             "DPD sends periodic R-U-THERE messages when no traffic is seen and declares the peer dead after "
             "several missed replies, clearing the SAs so the tunnel can be rebuilt. Without DPD a tunnel can "
             "stay half-open after the remote side reboots. Set the interval to 10 seconds with 3 retries."),
        ],
    },
    {
        "id": "snmp-monitoring-guide",
        "title": "Network Monitoring with SNMP and Syslog",
        "format": "md",
        "product": "general",
        "version": "1.0",
        "document_type": "operations_guide",
        "published_at": "2025-09-15",
        "updated_at": "2026-01-05",
        "sections": [
            (["SNMP Versions"],
             "SNMPv1 and v2c authenticate with a community string sent in clear text and should be limited to "
             "read-only access from trusted hosts. SNMPv3 adds user-based authentication and encryption. Use "
             "the authPriv security level with SHA-256 and AES for all new deployments."),
            (["Configuring SNMPv3"],
             "Create a view that limits which OIDs are visible, a group bound to that view with security level "
             "authPriv, and a user in the group with authentication and privacy passphrases. Restrict polling "
             "to the monitoring server's address with an access list."),
            (["Key Interface Counters"],
             "Poll ifHCInOctets and ifHCOutOctets for utilization, ifInErrors for corrupted frames, and "
             "ifOutDiscards for packets dropped because the egress queue was full. Rising ifInErrors points to "
             "physical problems, while rising ifOutDiscards points to congestion. Use 64-bit counters on links "
             "faster than 100 Mbit/s to avoid counter wrap."),
            (["Syslog Integration"],
             "Send logs to a central collector with accurate timestamps from NTP so events from different "
             "devices can be correlated. Log at informational level to the collector but keep console logging "
             "at critical to avoid CPU load during event storms."),
            (["Threshold Alerting"],
             "Alert on rates rather than absolute counter values: for example more than 0.1 percent input errors "
             "over five minutes, or utilization above 80 percent for fifteen minutes. Suppress alerts for "
             "interfaces that are administratively down to reduce noise."),
        ],
    },
]

DOCS += [
    {
        "id": "s300-firmware-upgrade",
        "title": "SwitchCore S300 Software Upgrade Guide",
        "format": "md", "product": "switchcore_s300", "version": "3.1", "document_type": "procedure",
        "published_at": "2026-02-20", "updated_at": "2026-04-14",
        "sections": [
            (["Before You Upgrade"],
             "Check the release notes for the minimum boot loader version, copy the running configuration to an "
             "external server, and confirm free space with 'dir flash:'. A stacked S300 upgrades every member, so "
             "plan for the whole stack to reload together."),
            (["Installing the Image"],
             "Copy the image with 'copy scp://<user>@<server>/<image> flash:' or from a USB drive with "
             "'copy usb0:<image> flash:'. Point the switch at it with 'boot system flash:<image>', save with "
             "'write memory' and reload. Access ports stop forwarding for roughly three minutes while the stack "
             "boots."),
            (["Returning to the Previous Release"],
             "Keep the old image on flash. To go back, set 'boot system flash:<old-image>' and reload. If the "
             "switch fails to boot, interrupt the boot loader with the break key on the console and boot the old "
             "image manually."),
            (["Upgrade Errors"],
             "%BOOT-3-IMAGE_INVALID means the image failed verification or is for another hardware model. "
             "%STACK-4-VERSION_MISMATCH means a member runs a different release and was not admitted to the "
             "stack; upgrade that member individually with 'software auto-upgrade'."),
        ],
    },
    {
        "id": "w20-firmware-upgrade",
        "title": "AirLink W20 Access Point Firmware Management",
        "format": "html", "product": "airlink_w20", "version": "1.4", "document_type": "procedure",
        "published_at": "2026-03-12", "updated_at": "2026-05-02",
        "sections": [
            (["Controller-Managed Upgrades"],
             "W20 access points download firmware from their controller automatically when the controller is "
             "upgraded. Use staged rollout groups so that only a portion of the access points in a building reboot "
             "at once and clients can roam to neighbours that are still running."),
            (["Access Point Stuck in a Boot Loop"],
             "An access point that keeps restarting after an upgrade, with its LED cycling amber and green, "
             "usually has a corrupted image or insufficient power. Move it to a port with 802.3at power, then hold "
             "the reset button for 20 seconds to boot the recovery image and fetch firmware again."),
            (["Firmware Version Compatibility"],
             "An access point running firmware older than the controller supports cannot join it and appears as "
             "'image mismatch' in the controller inventory. The controller pushes a compatible image if "
             "'ap.auto_upgrade' is enabled; otherwise upgrade the AP manually over TFTP."),
        ],
    },
    {
        "id": "s300-interface-troubleshooting",
        "title": "SwitchCore S300 Port and Transceiver Troubleshooting",
        "format": "pdf", "product": "switchcore_s300", "version": "3.1", "document_type": "troubleshooting_guide",
        "published_at": "2026-01-25", "updated_at": "2026-05-08",
        "sections": [
            (["Reading Interface Counters"],
             "'show interfaces <port> counters errors' lists input errors, CRC, giants, runts and output "
             "discards for each port. Clear the counters, wait, and look again; historic errors from a cabling "
             "change long ago are not interesting. Giants on a port usually mean a jumbo-frame MTU mismatch with "
             "the neighbour."),
            (["Power over Ethernet Problems"],
             "If an IP phone or access point on a PoE port does not power up, check the remaining budget with "
             "'show power inline'. %ILPOWER-5-POWER_DENIED means the switch has no budget left for the port. A "
             "device that powers on but keeps restarting may need more power class than the port can give."),
            (["Transceiver Not Recognised"],
             "%PHY-4-UNSUPPORTED_SFP means the module is not on the supported list and the port stays down. "
             "'service unsupported-transceiver' allows it, but third-party modules may not report diagnostics. "
             "Check that the module type matches the fibre: a long-reach optic on a short patch can overload the "
             "receiver."),
            (["Unidirectional Links"],
             "A fibre link where one strand is broken can stay up in one direction only, causing black holes and "
             "spanning tree loops. UDLD detects this by exchanging echo messages and err-disables the port when "
             "the neighbour stops acknowledging. Enable 'udld aggressive' on fibre uplinks."),
        ],
    },
    {
        "id": "s300-link-aggregation",
        "title": "SwitchCore S300 Link Aggregation (LACP)",
        "format": "pdf", "product": "switchcore_s300", "version": "3.1", "document_type": "configuration_guide",
        "published_at": "2026-01-08", "updated_at": "2026-02-18",
        "sections": [
            (["Configuring an LACP Bundle"],
             "Add each member with 'channel-group <n> mode active' and configure VLANs and trunking on the "
             "port-channel interface rather than the members. All members must share speed, duplex, VLAN "
             "settings and MTU."),
            (["Members in Suspended State"],
             "A member shown as suspended (s) in 'show etherchannel summary' did not receive LACP messages from "
             "the partner or has settings that differ from the bundle. Compare the member and port-channel "
             "configuration, and confirm the far end is configured as a bundle too."),
            (["Uneven Load Across Members"],
             "Traffic is assigned to a member by hashing packet headers, so a single large flow always uses one "
             "link and a bundle of four 10G links cannot give one transfer 40G. With few hosts, change the hash "
             "with 'port-channel load-balance src-dst-ip-port' to spread flows more evenly."),
        ],
    },
    {
        "id": "r500-qos-configuration",
        "title": "NetEdge R500 QoS Configuration Guide",
        "format": "md", "product": "netedge_r500", "version": "2.0", "document_type": "configuration_guide",
        "published_at": "2026-02-01", "updated_at": "2026-03-30",
        "sections": [
            (["Classification and Marking"],
             "Define traffic classes with 'qos.class.<name>.match' using DSCP values, access lists or "
             "applications, and set markings at the edge so the core only has to trust them. Re-mark traffic "
             "from untrusted ports to default."),
            (["Policing versus Shaping"],
             "A policer drops or re-marks traffic above a rate immediately, which causes TCP to back off "
             "sharply. A shaper buffers the excess and sends it later, smoothing bursts at the cost of extra "
             "delay. Shape on the egress toward a slower provider link; police inbound traffic you do not "
             "control."),
            (["Priority Queue"],
             "'qos.policy.<name>.priority_percent' reserves a strict priority queue that is always served "
             "first. Cap it, because an uncapped priority queue can starve every other class during congestion."),
            (["Verifying a QoS Policy"],
             "'show qos interface <name>' shows offered rate, drops and queue depth per class. Drops in the "
             "default class during busy periods are expected; drops in the priority class mean its cap is too "
             "small for the real voice load."),
        ],
    },
    {
        "id": "w20-alarm-reference",
        "title": "AirLink W20 Alarm Reference",
        "format": "pdf", "product": "airlink_w20", "version": "1.4", "document_type": "reference",
        "published_at": "2026-03-12", "updated_at": "2026-06-10",
        "sections": [
            (["AP-ALM-201 Radar Detected"],
             "Severity: minor. A radar pulse was detected on a DFS channel in the 5 GHz band, so the radio left "
             "the channel and cannot return to it for 30 minutes. Clients see a brief disconnection. Frequent "
             "events near airports or weather stations justify excluding DFS channels."),
            (["AP-ALM-305 Insufficient PoE Power"],
             "Severity: major. The access point negotiated less power than it needs and disabled its second "
             "radio and USB port. Connect it to an 802.3at or 802.3bt port, or check the switch PoE budget."),
            (["AP-ALM-410 Controller Unreachable"],
             "Severity: critical. The access point lost its control tunnel to the controller for more than 60 "
             "seconds. Existing clients stay connected in local switching mode but no new configuration can be "
             "applied. Check routing to the controller and that UDP 5246 and 5247 are permitted."),
            (["AP-ALM-512 Rogue Access Point"],
             "Severity: warning. An unknown access point is broadcasting one of your SSIDs or is connected to "
             "your wired network. Locate it with the signal strength map and remove it."),
        ],
    },
    {
        "id": "r500-nat-configuration",
        "title": "NetEdge R500 NAT Configuration and Troubleshooting",
        "format": "html", "product": "netedge_r500", "version": "2.0", "document_type": "configuration_guide",
        "published_at": "2026-01-28", "updated_at": "2026-04-09",
        "sections": [
            (["Source NAT and PAT"],
             "Port address translation lets many inside hosts share one public address by rewriting source "
             "ports. Configure it with 'nat.source.<rule>.translate = interface'. Each translation uses an entry in "
             "the session table until it times out."),
            (["Port Forwarding with Static NAT"],
             "To publish an internal server, map a public address and port to the inside address with "
             "'nat.destination.<rule>' and allow the traffic in the firewall policy. The rule matches the public "
             "address, so test from outside the network."),
            (["Hairpin NAT"],
             "Inside users who browse to the public address of an inside server reach the router, which must send "
             "the traffic straight back into the same interface. Enable 'nat.hairpin = true', or better, use split "
             "DNS so inside clients resolve the server's private address."),
            (["NAT Session Table Exhaustion"],
             "ERR_NAT_TABLE_FULL is logged when no translation entries are left; new connections fail while old "
             "ones keep working. Lower UDP and TCP idle timeouts, add public addresses to the pool, and find hosts "
             "opening thousands of sessions, which can indicate malware."),
        ],
    },
    {
        "id": "r500-high-availability",
        "title": "NetEdge R500 Gateway Redundancy with VRRP",
        "format": "md", "product": "netedge_r500", "version": "2.0", "document_type": "configuration_guide",
        "published_at": "2026-02-05", "updated_at": "2026-02-05",
        "sections": [
            (["Configuring VRRP"],
             "Two routers share a virtual gateway address; hosts use it as their default gateway. Configure "
             "'vrrp.group.<id>.virtual_ip' and a priority on each router; the higher priority becomes master and "
             "answers for the virtual MAC address."),
            (["Both Routers Become Master"],
             "If the routers stop hearing each other's advertisements, both declare themselves master and "
             "answer for the same address, causing intermittent reachability. Check that the VLAN between them "
             "carries multicast 224.0.0.18, that the group IDs and authentication match, and that no ACL blocks "
             "protocol 112."),
            (["Interface Tracking and Preemption"],
             "Track the uplink so the master lowers its priority when its WAN link fails and the backup takes "
             "over. Enable preemption so the preferred router takes the role back after recovery, with a delay "
             "to let routing converge first."),
        ],
    },
    {
        "id": "ntp-time-synchronization",
        "title": "Time Synchronization with NTP",
        "format": "md", "product": "general", "version": "1.0", "document_type": "operations_guide",
        "published_at": "2025-08-11", "updated_at": "2025-12-02",
        "sections": [
            (["Why Accurate Time Matters"],
             "Log correlation, certificate validation, authentication protocols and one-time password tokens "
             "all depend on correct clocks. A device whose clock is a few minutes off can fail to validate "
             "certificates or reject Kerberos tickets with no obvious error."),
            (["Configuring NTP Sources"],
             "Use at least three sources so a single bad clock can be outvoted. Devices should prefer internal "
             "servers that synchronize to reliable upstream references, and use authentication keys where "
             "supported."),
            (["Clock Not Synchronizing"],
             "If the clock never synchronizes, confirm UDP 123 is permitted, that the server is reachable, and "
             "that the configured server is itself synchronized: a stratum 16 server is unsynchronized. A very "
             "large offset may be rejected; set the clock manually close to the right time first."),
        ],
    },
    {
        "id": "tcp-performance-troubleshooting",
        "title": "TCP Throughput Troubleshooting",
        "format": "html", "product": "general", "version": "1.0", "document_type": "troubleshooting_guide",
        "published_at": "2025-12-01", "updated_at": "2026-03-01",
        "sections": [
            (["Bandwidth-Delay Product"],
             "A single TCP connection can only have one receive window of data in flight, so on long distance "
             "paths throughput is limited to window size divided by round trip time. A 64 KB window over a 100 ms "
             "path caps a transfer near 5 Mbit/s regardless of link speed. Enable window scaling on both hosts."),
            (["Retransmissions"],
             "Retransmissions show that segments were lost or delayed. A few percent is enough to cut throughput "
             "dramatically because TCP reduces its sending rate after every loss. Look for loss along the path "
             "before tuning hosts."),
            (["Zero Window and Resets"],
             "A receiver advertising a zero window is telling the sender it cannot accept more data, which points "
             "to a slow application rather than the network. Connections ended by RST packets are usually "
             "rejected by a firewall, a load balancer idle timeout, or a closed port."),
        ],
    },
    {
        "id": "r500-access-control-lists",
        "title": "NetEdge R500 Access Control Lists",
        "format": "md", "product": "netedge_r500", "version": "2.0", "document_type": "configuration_guide",
        "published_at": "2026-01-18", "updated_at": "2026-03-11",
        "sections": [
            (["Rule Order and the Implicit Deny"],
             "Rules are evaluated from top to bottom and the first match wins, so put specific rules before "
             "general ones. Every list ends with an invisible deny-all, so traffic not explicitly permitted is "
             "dropped."),
            (["ACLs Blocking Routing Protocols"],
             "An interface ACL that permits only user traffic also drops OSPF (IP protocol 89), BGP (TCP 179) and "
             "VRRP (protocol 112), so adjacencies fail right after the ACL is applied. Add explicit permits for "
             "control plane traffic at the top of the list."),
            (["Logging Rule Hits"],
             "Add 'log' to a rule to record matches, and use 'show acl <name> counters' to see which rules are "
             "being hit. Avoid logging high-volume permit rules because logging is handled by the CPU."),
        ],
    },
]
