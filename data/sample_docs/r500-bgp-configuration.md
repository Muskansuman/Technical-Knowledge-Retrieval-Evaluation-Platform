# NetEdge R500 BGP Configuration and Troubleshooting

## Configuring a BGP Neighbor

Enable BGP by setting the local autonomous system with the configuration key 'bgp.local_as'. Each peer is defined under 'bgp.neighbor.<address>' with at least 'remote_as' and 'update_source'. For eBGP peers that are not directly connected, set 'ebgp_multihop' to the number of hops. Apply the change with 'commit' and verify with 'show bgp summary', which lists every neighbor, its state and the number of prefixes received.

## Route Filtering with Prefix Lists

Never accept or advertise routes without a policy. Create a prefix list with 'policy.prefix_list.<name>' entries and attach it to a neighbor with 'import_policy' and 'export_policy'. Protect the router from a peer sending a full table by setting 'maximum_prefix'; when the limit is exceeded the session is torn down and alarm ALM-2003 may be raised if it keeps reconnecting.

## BGP Timers

The default keepalive interval is 30 seconds and the hold time is 90 seconds. If no keepalive or UPDATE arrives before the hold time expires the session is reset with a 'hold timer expired' notification. Lower timers speed up failure detection but increase the risk of false resets on a busy link; consider BFD for fast detection instead. Timers are negotiated: the lower hold time of the two peers is used.

## Troubleshooting BGP Session States

A session that stays in Idle usually means the neighbor address is unreachable or the configuration is incomplete. Active means the router is trying to open a TCP connection on port 179 and failing, often because of an ACL, a firewall or a wrong update source. OpenSent or OpenConfirm that never reaches Established indicates a parameter mismatch such as the wrong remote AS number or an authentication password mismatch. Check 'show bgp neighbor <address>' for the last error.

## Graceful Restart

Graceful restart lets a peer keep forwarding using stale routes while the BGP process restarts, for example during a supervisor switchover or software upgrade. Enable it on both peers with 'bgp.graceful_restart = true'. The restart time defaults to 120 seconds; stale routes are removed if the session does not re-establish in that window.
