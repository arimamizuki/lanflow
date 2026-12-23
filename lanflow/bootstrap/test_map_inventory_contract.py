"""Fast negative tests for the two extended container ABI inventory rows.
Run from lanflow/: python -m unittest bootstrap.test_map_inventory_contract
"""
import unittest

from bootstrap.runtime_inventory import POLICY, valid_abi


def entry(name, definition, declared=None, callers=""):
    return dict(symbol=name, group=POLICY.get(name), definition=definition,
                declared=declared, exported=True, implementation="C", callers=callers, stdlib="")


class MapInventoryContract(unittest.TestCase):
    def test_output_slot(self):
        sig = "void(ptr, ptr, ptr)"
        row = entry("lf_map_read_into", sig, sig, "values")
        self.assertTrue(valid_abi(row))
        for change in (dict(exported=False), dict(group=None), dict(callers=""),
                       dict(declared=None), dict(definition="void(ptr, ptr)"),
                       dict(declared="ptr()", definition="ptr()")):
            with self.subTest(change=change):
                self.assertFalse(valid_abi(dict(row, **change)))

    def test_only_one_named_c_export(self):
        row = entry("lf_private_map", "ptr()")
        self.assertTrue(valid_abi(row))
        for change in (dict(symbol="lf_unlisted"), dict(group="tasks"), dict(exported=False),
                       dict(definition="ptr(ptr)"), dict(declared="ptr()"), dict(callers="stage3"),
                       dict(implementation="LanFlow + C"), dict(stdlib="lfcore_key_word")):
            with self.subTest(change=change):
                self.assertFalse(valid_abi(dict(row, **change)))
