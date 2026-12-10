# NetEdge R500 Firmware Upgrade Procedure (Release 1.2)

## Prerequisites

Release 1.2 upgrades are performed over TFTP. Confirm that at least 64 MB of flash is free with 'show flash', save the running configuration, and schedule a maintenance window because the router reboots and forwarding stops for about four minutes.

## Upgrade Procedure

Copy the image from the TFTP server with 'system upgrade tftp <server> <image-file>'. The router verifies the checksum, writes the image to the single boot partition and asks for confirmation before rebooting. After the reload, run 'show version' to confirm the new release.

## Rollback

Release 1.2 has a single boot partition, so rolling back means reinstalling the previous image over TFTP with the same command. Keep a copy of the old image on the TFTP server before you begin.

## Error Messages During Upgrade

ERR_TFTP_TIMEOUT means the router could not reach the TFTP server or UDP port 69 is blocked. ERR_CHECKSUM means the file was corrupted in transfer; download it again.
