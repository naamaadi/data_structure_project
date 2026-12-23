"""Behavioral and invariant tests for TreeList.

Run from this directory with: python -m unittest -v test_tree_list.py
"""

import random
import unittest

from TreeList import TreeList


class TreeListTests(unittest.TestCase):
    def assert_tree_invariants(self, tree: TreeList, expected_nodes: list):
        expected_values = [node.value for node in expected_nodes]
        self.assertEqual(tree.length(), len(expected_nodes))
        self.assertEqual(tree.list_to_array(), expected_values)
        self.assertIs(tree.first(), expected_nodes[0] if expected_nodes else None)
        self.assertIs(tree.last(), expected_nodes[-1] if expected_nodes else None)

        def inspect(node, expected_parent=None, on_left_spine=True):
            if not node.is_real_node():
                self.assertIs(node, tree.virtual_node)
                self.assertEqual(node.height, -1)
                self.assertEqual(node.size, 0)
                return -1, 0

            self.assertIs(node.parent, expected_parent)
            self.assertIsNotNone(node.left)
            self.assertIsNotNone(node.right)
            left_height, left_size = inspect(node.left, node, on_left_spine)
            right_height, right_size = inspect(node.right, node, False)
            expected_height = 1 + max(left_height, right_height)
            expected_size = 1 + left_size + right_size

            self.assertEqual(node.height, expected_height)
            # Lazy trees do not maintain sizes on the left spine.
            if not (tree.is_lazy and on_left_spine):
                self.assertEqual(node.size, expected_size)
            self.assertLessEqual(abs(left_height - right_height), 1)
            return expected_height, expected_size

        height, size = inspect(tree.root)
        self.assertEqual(tree.get_height(), height)
        self.assertEqual(size, len(expected_nodes))

        for index, expected_node in enumerate(expected_nodes):
            if not tree.is_lazy:
                self.assertIs(tree.retrieve(index)[0], expected_node)
            self.assertIs(tree.finger_retrieve(index)[0], expected_node)

    def append_value(self, tree: TreeList, nodes: list, value: str, use_finger=False):
        index = len(nodes)
        # Lazy trees only support the finger methods.
        use_finger = use_finger or tree.is_lazy
        insert = tree.finger_insert if use_finger else tree.insert
        node, search_time, rotations, upwards, size_updates = insert(index, value)

        self.assertEqual(node.value, value)
        retrieve = tree.finger_retrieve if use_finger else tree.retrieve
        self.assertIs(retrieve(index)[0], node)
        self.assertGreaterEqual(search_time, 1)
        self.assertGreaterEqual(rotations, 0)
        self.assertGreaterEqual(upwards, 0)
        self.assertGreaterEqual(size_updates, 0)
        nodes.append(node)
        return node

    def test_empty_tree_and_empty_retrieval(self):
        for is_lazy in (False, True):
            with self.subTest(is_lazy=is_lazy):
                tree = TreeList(is_lazy)
                self.assert_tree_invariants(tree, [])
                self.assertIs(tree.get_root(), tree.virtual_node)
                self.assertEqual(tree.get_height(), -1)
                for index in (-1, 0, 1):
                    self.assertEqual(tree.retrieve(index), (None, 1))
                    self.assertEqual(tree.finger_retrieve(index), (None, 1))

    def test_insert_methods_at_beginning_middle_and_end(self):
        operations = ((0, "b"), (0, "a"), (2, "d"), (2, "c"), (4, "e"))
        for is_lazy in (False, True):
            for use_finger in ((True,) if is_lazy else (False, True)):
                with self.subTest(is_lazy=is_lazy, use_finger=use_finger):
                    tree = TreeList(is_lazy)
                    nodes = []
                    for index, value in operations:
                        insert = tree.finger_insert if use_finger else tree.insert
                        node, search_time, rotations, upwards, size_updates = insert(
                            index, value
                        )
                        nodes.insert(index, node)
                        self.assertGreaterEqual(search_time, 1)
                        self.assertGreaterEqual(rotations, 0)
                        self.assertGreaterEqual(upwards, 0)
                        self.assertGreaterEqual(size_updates, 0)
                        self.assert_tree_invariants(tree, nodes)

    def test_each_avl_insertion_rotation_shape(self):
        cases = (
            ("LL", ((0, "b"), (0, "a"), (0, "c")), 1),
            ("RR", ((0, "b"), (1, "c"), (2, "a")), 1),
            ("LR", ((0, "b"), (0, "a"), (1, "c")), 2),
            ("RL", ((0, "b"), (1, "c"), (1, "a")), 2),
        )
        for use_finger in (False, True):
            for name, operations, expected_rotations in cases:
                with self.subTest(use_finger=use_finger, shape=name):
                    tree = TreeList(False)
                    nodes = []
                    rotations = 0
                    for index, value in operations:
                        insert = tree.finger_insert if use_finger else tree.insert
                        node, _, count, _, _ = insert(index, value)
                        nodes.insert(index, node)
                        rotations += count
                        self.assert_tree_invariants(tree, nodes)
                    self.assertEqual(rotations, expected_rotations)

    def test_retrieve_boundaries_and_path_costs(self):
        tree = TreeList(False)
        nodes = []
        for value in ("B", "A", "C"):
            self.append_value(tree, nodes, value)

        self.assertIs(tree.retrieve(0)[0], nodes[0])
        self.assertIs(tree.retrieve(2)[0], nodes[2])
        self.assertEqual(tree.retrieve(-1), (None, 3))
        self.assertEqual(tree.retrieve(3), (None, 3))

        self.assertIs(tree.finger_retrieve(0)[0], nodes[0])
        self.assertIs(tree.finger_retrieve(2)[0], nodes[2])
        self.assertEqual(tree.finger_retrieve(-1), (None, 2))
        self.assertEqual(
            tree.finger_retrieve(3),
            (None, 4),  # A -> B -> C -> virtual child
        )

    def test_finger_retrieve_ignores_stale_left_spine_sizes(self):
        tree = TreeList(True)
        nodes = []
        for value in range(31):
            self.append_value(tree, nodes, str(value))

        for index, expected_node in enumerate(nodes):
            curr = tree.first()
            while curr is not None:
                curr.size = -1000
                curr = curr.parent

            self.assertIs(tree.finger_retrieve(index)[0], expected_node)

    def test_finger_insert_rejects_out_of_range_indices_without_mutating(self):
        tree = TreeList(False)
        nodes = []
        self.append_value(tree, nodes, "a")
        self.append_value(tree, nodes, "b")

        for index in (-1, tree.length() + 1):
            with self.subTest(index=index):
                with self.assertRaises(IndexError):
                    tree.finger_insert(index, "invalid")
                self.assert_tree_invariants(tree, nodes)

    def test_search_returns_first_duplicate_and_minus_one_when_absent(self):
        tree = TreeList(False)
        nodes = []
        for value in ("x", "y", "x", "z", "x"):
            self.append_value(tree, nodes, value)

        self.assertEqual(tree.search("x"), 0)
        self.assertEqual(tree.search("y"), 1)
        self.assertEqual(tree.search("z"), 3)
        self.assertEqual(tree.search("missing"), -1)

    def test_successor_and_predecessor_stop_at_virtual_children(self):
        tree = TreeList(False)
        nodes = []
        for value in ("b", "a", "c"):
            self.append_value(tree, nodes, value)

        self.assertIsNone(tree._predecessor(nodes[0]))
        self.assertIs(tree._successor(nodes[0]), nodes[1])
        self.assertIs(tree._predecessor(nodes[1]), nodes[0])
        self.assertIsNone(tree._successor(nodes[2]))

    def test_delete_leaf_and_single_child_roots(self):
        tree = TreeList(False)
        nodes = []
        for value in ("a", "b", "c", "d", "e", "f", "g"):
            self.append_value(tree, nodes, value)

        leaf = next(
            node
            for node in nodes
            if not node.left.is_real_node() and not node.right.is_real_node()
        )
        nodes.remove(leaf)
        tree.delete(leaf)
        self.assert_tree_invariants(tree, nodes)

        for insert_at_front in (False, True):
            with self.subTest(insert_at_front=insert_at_front):
                one_child_tree = TreeList(False)
                one_child_nodes = []
                self.append_value(one_child_tree, one_child_nodes, "root")
                if insert_at_front:
                    child, *_ = one_child_tree.insert(0, "child")
                    one_child_nodes.insert(0, child)
                else:
                    child, *_ = one_child_tree.insert(1, "child")
                    one_child_nodes.append(child)

                root = one_child_tree.get_root()
                self.assertIsNotNone(root)
                assert root is not None
                self.assertIsNotNone(root.left)
                self.assertIsNotNone(root.right)
                assert root.left is not None and root.right is not None
                self.assertTrue(root.left.is_real_node() ^ root.right.is_real_node())
                one_child_tree.delete(root)
                one_child_nodes.remove(root)
                self.assert_tree_invariants(one_child_tree, one_child_nodes)
                self.assertIs(one_child_tree.get_root(), child)

    def test_delete_two_child_root_with_direct_and_deep_successors(self):
        for count, successor_is_direct in ((3, True), (7, False)):
            with self.subTest(count=count):
                tree = TreeList(False)
                nodes = []
                for value in range(count):
                    self.append_value(tree, nodes, str(value))

                root = tree.get_root()
                self.assertIsNotNone(root)
                assert root is not None
                self.assertIsNotNone(root.left)
                self.assertIsNotNone(root.right)
                assert root.left is not None and root.right is not None
                self.assertTrue(root.left.is_real_node())
                self.assertTrue(root.right.is_real_node())
                successor = tree._successor(root)
                self.assertIsNotNone(successor)
                assert successor is not None
                self.assertIs((successor.parent is root), successor_is_direct)

                nodes.remove(root)
                tree.delete(root)
                self.assert_tree_invariants(tree, nodes)

    def test_delete_first_last_and_final_item(self):
        tree = TreeList(False)
        nodes = []
        for value in ("a", "b", "c", "d", "e"):
            self.append_value(tree, nodes, value)

        first = nodes.pop(0)
        tree.delete(first)
        self.assert_tree_invariants(tree, nodes)

        last = nodes.pop()
        tree.delete(last)
        self.assert_tree_invariants(tree, nodes)

        while nodes:
            node = nodes.pop()
            tree.delete(node)
            self.assert_tree_invariants(tree, nodes)
        self.assertIs(tree.get_root(), tree.virtual_node)

    def test_delete_only_one_of_duplicate_values_by_node_identity(self):
        tree = TreeList(False)
        nodes = []
        for value in ("same", "other", "same", "same"):
            self.append_value(tree, nodes, value)

        removed = nodes.pop(2)
        tree.delete(removed)
        self.assert_tree_invariants(tree, nodes)
        self.assertEqual(tree.search("same"), 0)

    def test_seeded_mixed_operations_preserve_all_invariants(self):
        for is_lazy in (False, True):
            for seed in (7, 29, 101):
                with self.subTest(is_lazy=is_lazy, seed=seed):
                    rng = random.Random(seed)
                    tree = TreeList(is_lazy)
                    nodes = []

                    for step in range(150):
                        if not nodes or rng.random() < 0.58:
                            index = rng.randrange(len(nodes) + 1)
                            value = f"{seed}:{step}"
                            insert = (
                                tree.finger_insert
                                if is_lazy or rng.random() < 0.5
                                else tree.insert
                            )
                            node, *_ = insert(index, value)
                            nodes.insert(index, node)
                        else:
                            index = rng.randrange(len(nodes))
                            node = nodes.pop(index)
                            tree.delete(node)

                        self.assert_tree_invariants(tree, nodes)


if __name__ == "__main__":
    unittest.main()
