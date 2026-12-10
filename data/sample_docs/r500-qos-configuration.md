# NetEdge R500 QoS Configuration Guide

## Classification and Marking

Define traffic classes with 'qos.class.<name>.match' using DSCP values, access lists or applications, and set markings at the edge so the core only has to trust them. Re-mark traffic from untrusted ports to default.

## Policing versus Shaping

A policer drops or re-marks traffic above a rate immediately, which causes TCP to back off sharply. A shaper buffers the excess and sends it later, smoothing bursts at the cost of extra delay. Shape on the egress toward a slower provider link; police inbound traffic you do not control.

## Priority Queue

'qos.policy.<name>.priority_percent' reserves a strict priority queue that is always served first. Cap it, because an uncapped priority queue can starve every other class during congestion.

## Verifying a QoS Policy

'show qos interface <name>' shows offered rate, drops and queue depth per class. Drops in the default class during busy periods are expected; drops in the priority class mean its cap is too small for the real voice load.
