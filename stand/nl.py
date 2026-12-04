#!/usr/bin/env python3
"""Минимальная замена `ip` через rtnetlink (в контейнере нет iproute2).
usage:
  nl.py veth NAME_A NS_A NAME_B NS_B   # пара veth, концы сразу в netns
  nl.py bridge NAME                     # мост в текущем netns
  nl.py master DEV BRIDGE
  nl.py addr DEV CIDR
  nl.py up DEV
  nl.py route GW                        # маршрут по умолчанию
"""
import os, socket, struct, sys

NLM_F_REQUEST, NLM_F_ACK, NLM_F_EXCL, NLM_F_CREATE = 1, 4, 0x200, 0x400
RTM_NEWLINK, RTM_NEWADDR, RTM_NEWROUTE = 16, 20, 24
IFLA_IFNAME, IFLA_MASTER, IFLA_LINKINFO, IFLA_NET_NS_FD = 3, 10, 18, 28
IFLA_INFO_KIND, IFLA_INFO_DATA, VETH_INFO_PEER = 1, 2, 1
IFA_ADDRESS, IFA_LOCAL, RTA_GATEWAY = 1, 2, 5
IFF_UP = 1

def attr(t, data):
    if isinstance(data, str):
        data = data.encode() + b"\0"
    ln = 4 + len(data)
    return struct.pack("HH", ln, t) + data + b"\0" * ((4 - ln % 4) % 4)

def ifinfo(index=0, flags=0, change=0):
    return struct.pack("BxHiII", socket.AF_UNSPEC, 0, index, flags, change)

def send(msg_type, flags, payload):
    s = socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, socket.NETLINK_ROUTE)
    s.bind((0, 0))
    hdr = struct.pack("IHHII", 16 + len(payload), msg_type, NLM_F_REQUEST | NLM_F_ACK | flags, 1, 0)
    s.send(hdr + payload)
    resp = s.recv(65536)
    err = struct.unpack("i", resp[16:20])[0]
    if err:
        raise OSError(-err, os.strerror(-err), sys.argv[1:])

def idx(dev):
    return socket.if_nametoindex(dev)

cmd, *a = sys.argv[1:]
if cmd == "veth":
    na, nsa, nb, nsb = a
    fa = os.open(f"/run/netns/{nsa}", os.O_RDONLY)
    fb = os.open(f"/run/netns/{nsb}", os.O_RDONLY)
    peer = ifinfo() + attr(IFLA_IFNAME, nb) + attr(IFLA_NET_NS_FD, struct.pack("I", fb))
    info = attr(IFLA_INFO_KIND, "veth") + attr(IFLA_INFO_DATA, attr(VETH_INFO_PEER, peer))
    send(RTM_NEWLINK, NLM_F_CREATE | NLM_F_EXCL,
         ifinfo() + attr(IFLA_IFNAME, na) + attr(IFLA_NET_NS_FD, struct.pack("I", fa)) + attr(IFLA_LINKINFO, info))
elif cmd == "bridge":
    send(RTM_NEWLINK, NLM_F_CREATE | NLM_F_EXCL,
         ifinfo() + attr(IFLA_IFNAME, a[0]) + attr(IFLA_LINKINFO, attr(IFLA_INFO_KIND, "bridge")))
elif cmd == "master":
    send(RTM_NEWLINK, 0, ifinfo(idx(a[0])) + attr(IFLA_MASTER, struct.pack("I", idx(a[1]))))
elif cmd == "up":
    send(RTM_NEWLINK, 0, ifinfo(idx(a[0]), IFF_UP, IFF_UP))
elif cmd == "addr":
    dev, cidr = a
    ip, plen = cidr.split("/")
    raw = socket.inet_aton(ip)
    send(RTM_NEWADDR, NLM_F_CREATE | NLM_F_EXCL,
         struct.pack("BBBBI", socket.AF_INET, int(plen), 0, 0, idx(dev)) + attr(IFA_LOCAL, raw) + attr(IFA_ADDRESS, raw))
elif cmd == "route":
    send(RTM_NEWROUTE, NLM_F_CREATE | NLM_F_EXCL,
         struct.pack("BBBBBBBBI", socket.AF_INET, 0, 0, 0, 254, 3, 0, 1, 0) + attr(RTA_GATEWAY, socket.inet_aton(a[0])))
else:
    sys.exit(__doc__)
