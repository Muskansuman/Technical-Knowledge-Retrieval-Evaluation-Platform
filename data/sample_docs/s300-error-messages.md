# SwitchCore S300 System Message Guide

## %LINK-3-UPDOWN

Interface changed state to up or down. Occasional messages during maintenance are normal. Repeated up/down messages for the same port indicate a flapping link: check the cable, the transceiver, speed and duplex settings, and power saving features on the connected device.

## %PM-4-ERR_DISABLE

The port manager placed a port in err-disabled state because a protection feature fired. The message names the cause, for example bpduguard, psecure-violation, link-flap or udld. The port stays down until it is recovered manually with 'shutdown' then 'no shutdown' or automatically by errdisable recovery.

## %SW_MATM-4-MACFLAP_NOTIF

The same MAC address was learned on two different ports in quick succession. This usually means a layer 2 loop, a misconfigured server NIC team, or a virtual machine moving between hosts. Investigate the two ports named in the message.

## %PLATFORM-1-TCAM_FULL

The hardware forwarding table is full and new routes or ACL entries cannot be programmed, so affected traffic is switched in software or dropped. Reduce ACL size, summarize routes, or change the TCAM allocation profile with 'sdm prefer' and reload.

## Recovering Err-Disabled Ports

Enable automatic recovery per cause with 'errdisable recovery cause bpduguard' and set the timer with 'errdisable recovery interval 300'. Fix the underlying problem first; otherwise the port will cycle between up and err-disabled. 'show interfaces status err-disabled' lists affected ports and their reason.
