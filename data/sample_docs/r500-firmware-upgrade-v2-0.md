# NetEdge R500 Firmware Upgrade Procedure (Release 2.0)

## Prerequisites

Release 2.0 uses signed images and an A/B dual partition layout. You need an SCP or HTTPS server reachable from the management interface, at least 256 MB free on the inactive partition, and a current configuration backup. Upgrades from 1.x must first move to 1.8 before installing 2.0.

## Upgrade Procedure

Install the image to the standby partition with 'system firmware install scp://<server>/<image>'. The router validates the signature, writes the inactive partition and marks it for the next boot. Activate with 'system firmware activate' during the maintenance window; forwarding stops for under ninety seconds while the router reboots into the new partition.

## Rollback

Because the previous release stays on the other partition, rollback is a single command: 'system firmware rollback' reboots into the previous image. The router also rolls back automatically if the new image fails its health check three times after booting.

## Error Messages During Upgrade

ERR_IMG_SIGNATURE means the image signature could not be verified; the file may be corrupt, truncated, or not an official release. ERR_INSUFFICIENT_FLASH means the inactive partition lacks space; remove old core dumps with 'system storage cleanup'. ERR_UPGRADE_PATH means you attempted to skip a required intermediate release.
