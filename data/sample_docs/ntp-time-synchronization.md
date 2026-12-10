# Time Synchronization with NTP

## Why Accurate Time Matters

Log correlation, certificate validation, authentication protocols and one-time password tokens all depend on correct clocks. A device whose clock is a few minutes off can fail to validate certificates or reject Kerberos tickets with no obvious error.

## Configuring NTP Sources

Use at least three sources so a single bad clock can be outvoted. Devices should prefer internal servers that synchronize to reliable upstream references, and use authentication keys where supported.

## Clock Not Synchronizing

If the clock never synchronizes, confirm UDP 123 is permitted, that the server is reachable, and that the configured server is itself synchronized: a stratum 16 server is unsynchronized. A very large offset may be rejected; set the clock manually close to the right time first.
