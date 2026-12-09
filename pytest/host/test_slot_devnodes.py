"""FR-001: a slot holding several USB devices keeps serving one that exists."""
import slot_devnodes as sd

A, B = "usb-0:1.3.1:1.0", "usb-0:1.3.2:1.0"


def test_served_device_removed_rebinds_to_survivor():
    nodes = {A: "/dev/ttyUSB0", B: "/dev/ttyUSB1"}
    served, rebind = sd.release(nodes, A, "/dev/ttyUSB0")
    assert (served, rebind) == ("/dev/ttyUSB1", True)
    assert nodes == {B: "/dev/ttyUSB1"}


def test_other_device_removed_keeps_proxy():
    nodes = {A: "/dev/ttyUSB0", B: "/dev/ttyUSB1"}
    assert sd.release(nodes, B, "/dev/ttyUSB0") == ("/dev/ttyUSB0", False)


def test_last_device_removed_empties_slot():
    nodes = {A: "/dev/ttyUSB0"}
    assert sd.release(nodes, A, "/dev/ttyUSB0") == (None, False)
    assert nodes == {}


def test_unknown_key_removed_changes_nothing():
    nodes = {A: "/dev/ttyUSB0"}
    assert sd.release(nodes, "usb-0:1.4:1.0", "/dev/ttyUSB0") == ("/dev/ttyUSB0", False)


def test_reused_name_drops_the_ghost_entry():
    # a remove ignored during recovery left A; the kernel gives its name to C
    nodes = {A: "/dev/ttyUSB0"}
    dropped = sd.adopt(nodes, "usb-0:1.3:1.0", "/dev/ttyUSB0", exists=lambda p: True)
    assert dropped == [A]
    assert nodes == {"usb-0:1.3:1.0": "/dev/ttyUSB0"}


def test_vanished_node_dropped_on_add():
    nodes = {A: "/dev/ttyUSB7"}
    sd.adopt(nodes, B, "/dev/ttyUSB1", exists=lambda p: p != "/dev/ttyUSB7")
    assert nodes == {B: "/dev/ttyUSB1"}


def test_readd_same_key_is_not_stale():
    nodes = {A: "/dev/ttyUSB0", B: "/dev/ttyUSB1"}
    assert sd.adopt(nodes, A, "/dev/ttyUSB0", exists=lambda p: True) == []
    assert nodes == {A: "/dev/ttyUSB0", B: "/dev/ttyUSB1"}
