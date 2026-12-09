"""Devnode bookkeeping for a slot that holds more than one USB device (FR-001).

A slot maps every device whose `slot_key` matches its prefix — a dual-USB
board, or several boards behind a hub on the slot's port. The slot keeps them
in `_devnodes` (slot_key → devnode) and serves one of them, `devnode`, through
its RFC2217 proxy. Two things went wrong with that set, both seen on a bench
with a hub on SLOT2's port (2026-12-09):

* The served device was unplugged while another stayed. The slot moved
  `devnode` to the survivor but left the proxy — still bound to the vanished
  node — dead: `running: false`, `last_error: "Process died"`, connection
  refused on the slot's port, although a working device sat in the slot.
  Only a portal restart cleared it.
* A `remove` that arrives during flap recovery is ignored, so its entry stays.
  The kernel then hands the same name to the next device, and the slot lists
  `/dev/ttyUSB0` twice — one of them a ghost that keeps the slot `present`
  after the real device is gone.

These functions hold no locks and touch no hardware, so the host tier can test
them.
"""
import os


def adopt(devnodes: dict, slot_key: str, devnode: str, exists=os.path.exists) -> list:
    """Record *devnode* under *slot_key*, dropping entries it makes stale.

    An entry is stale when another slot_key claims the same devnode (the
    kernel reused the name, so the older owner is gone) or when its node no
    longer exists. Returns the slot_keys dropped.
    """
    dropped = [k for k, d in devnodes.items()
               if k != slot_key and (d == devnode or not exists(d))]
    for k in dropped:
        del devnodes[k]
    devnodes[slot_key] = devnode
    return dropped


def release(devnodes: dict, slot_key: str, served: str | None) -> tuple:
    """Forget *slot_key*; say which devnode the slot should serve now.

    Returns ``(new_served, rebind)``. ``new_served`` is None when the slot is
    empty. ``rebind`` is True when the served device was the one removed and
    another remains: the proxy must be restarted on ``new_served``, because
    the one running is bound to a node that no longer exists.
    """
    gone = devnodes.pop(slot_key, None)
    if not devnodes:
        return None, False
    if served is None or served == gone or served not in devnodes.values():
        return next(iter(devnodes.values())), True
    return served, False
