# DNS and DHCP Troubleshooting Handbook

## DNS Resolution Failures

NXDOMAIN means the authoritative server says the name does not exist; check spelling and the search domain. SERVFAIL means the resolver could not get an answer, often because of a DNSSEC validation failure or an unreachable authoritative server. A timeout means the client never reached its configured resolver. Test with 'nslookup' or 'dig' against a specific server to isolate the failing hop.

## Slow DNS Responses

Websites that take several seconds to start loading but then load quickly often point to slow name resolution. Check the round trip time to the resolver, whether the first configured resolver is down so clients wait for a timeout before trying the second, and whether the cache is too small.

## The DHCP DORA Exchange

A client obtains an address in four steps: Discover, Offer, Request and Acknowledge. Discover is a broadcast, so it does not cross a router unless a relay forwards it. A packet capture showing Discovers with no Offer means the server never heard the request or has no address to give.

## DHCP Pool Exhaustion

When every address in a scope is leased, new clients receive no offer and fall back to a link-local 169.254.x.x address. Guest networks with long lease times are the most frequent victims. Shorten the lease time, enlarge the subnet, or remove stale reservations.

## DHCP Relay

On a routed network, configure the gateway interface of each client subnet to relay DHCP to the server, for example 'ip helper-address <server>'. The relay inserts the gateway address so the server can pick the right scope. A missing or wrong helper address is the most common reason a new VLAN gets no addresses.
