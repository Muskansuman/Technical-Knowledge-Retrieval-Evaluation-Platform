# SwitchCore S300 Software Upgrade Guide

## Before You Upgrade

Check the release notes for the minimum boot loader version, copy the running configuration to an external server, and confirm free space with 'dir flash:'. A stacked S300 upgrades every member, so plan for the whole stack to reload together.

## Installing the Image

Copy the image with 'copy scp://<user>@<server>/<image> flash:' or from a USB drive with 'copy usb0:<image> flash:'. Point the switch at it with 'boot system flash:<image>', save with 'write memory' and reload. Access ports stop forwarding for roughly three minutes while the stack boots.

## Returning to the Previous Release

Keep the old image on flash. To go back, set 'boot system flash:<old-image>' and reload. If the switch fails to boot, interrupt the boot loader with the break key on the console and boot the old image manually.

## Upgrade Errors

%BOOT-3-IMAGE_INVALID means the image failed verification or is for another hardware model. %STACK-4-VERSION_MISMATCH means a member runs a different release and was not admitted to the stack; upgrade that member individually with 'software auto-upgrade'.
