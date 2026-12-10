# Network Monitoring with SNMP and Syslog

## SNMP Versions

SNMPv1 and v2c authenticate with a community string sent in clear text and should be limited to read-only access from trusted hosts. SNMPv3 adds user-based authentication and encryption. Use the authPriv security level with SHA-256 and AES for all new deployments.

## Configuring SNMPv3

Create a view that limits which OIDs are visible, a group bound to that view with security level authPriv, and a user in the group with authentication and privacy passphrases. Restrict polling to the monitoring server's address with an access list.

## Key Interface Counters

Poll ifHCInOctets and ifHCOutOctets for utilization, ifInErrors for corrupted frames, and ifOutDiscards for packets dropped because the egress queue was full. Rising ifInErrors points to physical problems, while rising ifOutDiscards points to congestion. Use 64-bit counters on links faster than 100 Mbit/s to avoid counter wrap.

## Syslog Integration

Send logs to a central collector with accurate timestamps from NTP so events from different devices can be correlated. Log at informational level to the collector but keep console logging at critical to avoid CPU load during event storms.

## Threshold Alerting

Alert on rates rather than absolute counter values: for example more than 0.1 percent input errors over five minutes, or utilization above 80 percent for fifteen minutes. Suppress alerts for interfaces that are administratively down to reduce noise.
