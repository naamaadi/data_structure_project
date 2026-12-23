"""Extended TreeList tests: exact counters, exhaustive small trees, lazy mode.

Counters are checked against an independent model (plain tuples, no parent
links), so a bug in TreeList cannot hide in the expected values.
"""

import itertools
import math
import random
import unittest
from unittest import mock

from TreeList import AVLNode, TreeList


# --- Independent AVL model: a tree is None or (value, left, right) ---

def height(t):
    return -1 if t is None else 1 + max(height(t[1]), height(t[2]))


def size(t):
    return 0 if t is None else 1 + size(t[1]) + size(t[2])


def rotate_right(t):
    v, (lv, ll, lr), r = t
    return (lv, ll, (v, lr, r))


def rotate_left(t):
    v, l, (rv, rl, rr) = t
    return (rv, (v, l, rl), rr)


def fix(t):
    """Return (balanced tree, number of rotations)."""
    v, l, r = t
    bf = height(l) - height(r)
    if bf == 2:
        if height(l[1]) < height(l[2]):
            return rotate_right((v, rotate_left(l), r)), 2
        return rotate_right(t), 1
    if bf == -2:
        if height(r[2]) < height(r[1]):
            return rotate_left((v, l, rotate_right(r))), 2
        return rotate_left(t), 1
    return t, 0


def path_to_gap(t, i):
    """Directions from the root to the gap before index i."""
    path = ""
    while t is not None:
        left = size(t[1])
        if i <= left:
            path, t = path + "L", t[1]
        else:
            path, t, i = path + "R", t[2], i - left - 1
    return path


def path_to_index(t, i):
    path = ""
    while i != size(t[1]):
        if i < size(t[1]):
            path, t = path + "L", t[1]
        else:
            path, t, i = path + "R", t[2], i - size(t[1]) - 1
    return path


def nodes_between(a, b):
    """Number of nodes on the simple path between two root paths."""
    common = 0
    while common < min(len(a), len(b)) and a[common] == b[common]:
        common += 1
    return len(a) + len(b) - 2 * common + 1


def spine_path(t):
    return "" if t[1] is None else "L" + spine_path(t[1])


def model_insert(t, i, value):
    """Return (tree, rotations, upwards, allowed size_updates)."""
    def go(t, i, depth):
        if t is None:
            return (value, None, None), None, 0
        v, l, r = t
        left = size(l)
        if i <= left:
            l, done, up = go(l, i, depth + 1)
        else:
            r, done, up = go(r, i - left - 1, depth + 1)
        new = (v, l, r)
        if done is not None:
            return new, done, up
        new, rotations = fix(new)
        if rotations:
            return new, (rotations, {depth}), up
        if height(new) == height(t):
            # The assignment allows this node to be counted in either phase.
            return new, (0, {depth, depth + 1}), up
        return new, None, up + 1

    new, done, up = go(t, i, 0)
    rotations, updates = done or (0, {0})
    return new, rotations, up, updates


def model_delete(t, i):
    v, l, r = t
    left = size(l)
    if i < left:
        t = (v, model_delete(l, i), r)
    elif i > left:
        t = (v, l, model_delete(r, i - left - 1))
    elif l is None or r is None:
        return l if r is None else r
    else:
        successor = r
        while successor[1] is not None:
            successor = successor[1]
        t = (successor[0], l, model_delete(r, 0))
    return fix(t)[0]


def shape(tree):
    def go(node):
        if not node.is_real_node():
            return None
        return (node.value, go(node.left), go(node.right))
    return go(tree.root)


class ExtendedTests(unittest.TestCase):
    def check(self, tree, nodes):
        """Check structure and list fields. Lazy left-spine sizes are ignored."""
        self.assertEqual(tree.length(), len(nodes))
        self.assertIs(tree.first(), nodes[0] if nodes else None)
        self.assertIs(tree.last(), nodes[-1] if nodes else None)
        in_order = []

        def go(node, parent, on_spine):
            if not node.is_real_node():
                self.assertIs(node, tree.virtual_node)
                return -1, 0
            self.assertIs(node.parent, parent)
            lh, ls = go(node.left, node, on_spine)
            in_order.append(node)
            rh, rs = go(node.right, node, False)
            self.assertLessEqual(abs(lh - rh), 1)
            self.assertEqual(node.height, 1 + max(lh, rh))
            if not (tree.is_lazy and on_spine):
                self.assertEqual(node.size, 1 + ls + rs)
            return node.height, 1 + ls + rs

        self.assertEqual(tree.get_height(), go(tree.root, None, True)[0])
        self.assertEqual(len(in_order), len(nodes))
        self.assertTrue(all(a is b for a, b in zip(in_order, nodes)))
        virtual = tree.virtual_node
        self.assertEqual((virtual.height, virtual.size), (-1, 0))
        self.assertIsNone(virtual.parent)

    def insert_and_compare(self, tree, nodes, model, i, value, finger):
        gap = path_to_gap(model, i)
        if model is None:
            search = 1
        elif finger:
            search = nodes_between(spine_path(model), gap[:-1]) + 1
        else:
            search = len(gap) + 1
        model, rotations, upwards, updates = model_insert(model, i, value)

        method = tree.finger_insert if finger else tree.insert
        node, *counters = method(i, value)
        nodes.insert(i, node)
        self.assertEqual(node.value, value)
        self.assertEqual(counters[:3], [search, rotations, upwards])
        if tree.is_lazy:
            # Ancestors on the left spine are never counted.
            on_spine = len(gap) - len(gap.lstrip("L")) + 1
            updates = {max(0, count - on_spine) for count in updates}
        self.assertIn(counters[3], updates)
        self.assertEqual(shape(tree), model)
        return model

    def build(self, indices, lazy=False):
        tree, nodes = TreeList(lazy), []
        for value, i in enumerate(indices):
            nodes.insert(i, tree.finger_insert(i, str(value))[0])
        return tree, nodes

    def test_every_insertion_sequence_up_to_six_items(self):
        sequences = list(itertools.product(*(range(k + 1) for k in range(6))))
        for finger in (False, True):
            for indices in sequences:
                with self.subTest(finger=finger, indices=indices):
                    tree, nodes, model = TreeList(False), [], None
                    for value, i in enumerate(indices):
                        model = self.insert_and_compare(
                            tree, nodes, model, i, str(value), finger)
                    self.check(tree, nodes)

    def test_every_single_deletion_up_to_seven_items(self):
        for lazy in (False, True):
            for count in range(1, 8):
                seen = set()
                for indices in itertools.product(*(range(k + 1) for k in range(count))):
                    model = None
                    for i in indices:
                        model = model_insert(model, i, "")[0]
                    if model in seen:
                        continue
                    seen.add(model)
                    for i in range(count):
                        with self.subTest(lazy=lazy, indices=indices, deleted=i):
                            tree, nodes = self.build(indices, lazy)
                            expected = model_delete(shape(tree), i)
                            tree.delete(nodes.pop(i))
                            self.check(tree, nodes)
                            self.assertEqual(shape(tree), expected)

    def test_random_insertions_have_exact_counters(self):
        rng = random.Random(1)
        for lazy in (False, True):
            tree, nodes, model = TreeList(lazy), [], None
            for step in range(150):
                i = rng.choice([0, step, rng.randint(0, step)])
                finger = lazy or rng.random() < 0.5
                model = self.insert_and_compare(tree, nodes, model, i, str(step), finger)
                self.check(tree, nodes)

    def test_assignment_examples(self):
        # Insert 3, 1, 2: a height change, then a double rotation.
        tree = TreeList(False)
        self.assertEqual(tree.insert(0, "3")[1:], (1, 0, 0, 0))
        self.assertEqual(tree.insert(0, "1")[1:], (2, 0, 1, 0))
        self.assertEqual(tree.insert(1, "2")[1:], (3, 2, 1, 0))
        # Insert 5 into 2(1, 3(-, 4)): one height change and one rotation.
        tree = TreeList(False)
        for i, value in ((0, "2"), (0, "1"), (2, "3"), (3, "4")):
            tree.insert(i, value)
        self.assertEqual(tree.insert(4, "5")[1:], (4, 1, 1, 1))

    def test_retrieval_costs_for_every_index(self):
        rng = random.Random(2)
        for count in (1, 2, 3, 4, 7, 12, 40, 100):
            for lazy in (False, True):
                tree, nodes = self.build([rng.randint(0, k) for k in range(count)], lazy)
                model = shape(tree)
                first, last = spine_path(model), path_to_index(model, count - 1)
                for i, node in enumerate(nodes):
                    with self.subTest(count=count, lazy=lazy, i=i):
                        path = path_to_index(model, i)
                        found, cost = tree.finger_retrieve(i)
                        self.assertIs(found, node)
                        self.assertEqual(cost, nodes_between(first, path))
                        if not lazy:
                            found, cost = tree.retrieve(i)
                            self.assertIs(found, node)
                            self.assertEqual(cost, len(path) + 1)
                for i in (count, count + 5):
                    self.assertEqual(tree.finger_retrieve(i),
                                     (None, nodes_between(first, last) + 1))
                    if not lazy:
                        self.assertEqual(tree.retrieve(i), (None, len(last) + 2))
                self.assertEqual(tree.finger_retrieve(-1), (None, 2))

    def test_deletion_with_cascading_rotations(self):
        # Sparsest AVL tree of height 6: removing its shallow end cascades.
        def sparse(h):
            if h < 0:
                return None
            return ("", sparse(h - 2), sparse(h - 1))

        # Inserting level by level builds the model without any rotations.
        model = sparse(6)
        level, placed, indices = [(model, 0)], [], []
        while level:
            following = []
            for t, offset in level:
                if t is None:
                    continue
                rank = offset + size(t[1])
                indices.append(sum(other < rank for other in placed))
                placed.append(rank)
                following += [(t[1], offset), (t[2], rank + 1)]
            level = following
        tree, nodes = self.build(indices)
        with mock.patch.object(tree, "_rotate_left", wraps=tree._rotate_left) as rotate:
            expected = model_delete(shape(tree), 0)
            tree.delete(nodes.pop(0))
            self.assertGreaterEqual(rotate.call_count, 2)
        self.check(tree, nodes)
        self.assertEqual(shape(tree), expected)

    def test_draining_in_different_orders_and_reusing_the_tree(self):
        rng = random.Random(3)
        pickers = {
            "front": lambda n: 0,
            "back": lambda n: n - 1,
            "middle": lambda n: n // 2,
            "random": rng.randrange,
        }
        for lazy in (False, True):
            for name, pick in pickers.items():
                with self.subTest(lazy=lazy, order=name):
                    tree, nodes = self.build(range(64), lazy)
                    while nodes:
                        tree.delete(nodes.pop(pick(len(nodes))))
                        self.check(tree, nodes)
                    self.assertEqual(tree.finger_retrieve(0), (None, 1))
                    node, *counters = tree.finger_insert(0, "again")
                    self.assertEqual(counters, [1, 0, 0, 0])
                    self.check(tree, [node])

    def test_lazy_mode_with_finger_operations_only(self):
        for seed in range(5):
            rng = random.Random(seed)
            tree, nodes = TreeList(True), []
            for step in range(300):
                # Grow first, then shrink.
                if not nodes or rng.random() < (0.7 if step < 150 else 0.35):
                    i = rng.choice([0, len(nodes), rng.randint(0, len(nodes))])
                    nodes.insert(i, tree.finger_insert(i, str(step))[0])
                else:
                    tree.delete(nodes.pop(rng.choice([0, rng.randrange(len(nodes))])))
                self.check(tree, nodes)
                # Nothing may rely on the stored left-spine sizes.
                node = tree.first()
                while node is not None:
                    node.size = -1000
                    node = node.parent
                if nodes:
                    i = rng.randrange(len(nodes))
                    self.assertIs(tree.finger_retrieve(i)[0], nodes[i])

    def test_search_and_empty_string_values(self):
        tree = TreeList(False)
        for i, value in enumerate(["b", "", "a", "", "b"]):
            tree.insert(i, value)
        self.assertEqual([tree.search(v) for v in ("b", "", "a", "z")], [0, 1, 2, -1])
        tree.delete(tree.first())
        self.assertEqual(tree.search("b"), 3)
        self.assertEqual(TreeList(False).search("a"), -1)

    def test_trees_do_not_share_state(self):
        a, b = TreeList(False), TreeList(False)
        a.insert(0, "x")
        self.assertEqual((b.length(), b.list_to_array(), b.first()), (0, [], None))

    def test_large_trees_stay_shallow(self):
        count, rng = 5000, random.Random(4)
        for name, index in (("front", lambda k: 0), ("back", lambda k: k),
                            ("random", lambda k: rng.randint(0, k))):
            for lazy in (False, True):
                with self.subTest(order=name, lazy=lazy):
                    tree, nodes = self.build([index(k) for k in range(count)], lazy)
                    self.check(tree, nodes)
                    self.assertLessEqual(tree.get_height(), 1.4405 * math.log2(count + 2))

    def test_lazy_insert_skips_left_spine_sizes(self):
        # Every ancestor of a new first node is on the left spine, where a lazy
        # tree does not maintain sizes, so there is nothing to update.
        tree = TreeList(True)
        updates = [tree.finger_insert(0, str(k))[4] for k in range(50)]
        self.assertEqual(sum(updates), 0)

    def test_finger_retrieve_near_front_is_independent_of_n(self):
        # A finger search costs O(log i), so i=1 must not get slower as n grows.
        def accesses(count):
            tree, _ = self.build(range(count))
            calls = 0

            def counting(node, name):
                nonlocal calls
                calls += 1
                return object.__getattribute__(node, name)

            with mock.patch.object(AVLNode, "__getattribute__", counting):
                tree.finger_retrieve(1)
            return calls

        self.assertEqual(accesses(63), accesses(4095))


if __name__ == "__main__":
    unittest.main()
