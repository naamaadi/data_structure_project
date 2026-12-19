"""Next to TreeList.py, run python3.15 student_tester.py using Python 3.15.2."""


def main():
    from TreeList import TreeList
    tree = TreeList(False)  # Case 01 - Empty tree and retrieval.
    assert tree.length() == 0
    assert tree.list_to_array() == []
    node, search_time = tree.retrieve(0)
    assert node is None and search_time == 1
    node, search_time = tree.finger_retrieve(0)
    assert node is None and search_time == 1
    # Case 02 - Insert B, A, and C, in that order.
    #   B        B        B
    #           /        / \
    #          A        A   C
    tree.insert(0, "B")
    assert tree.length() == 1
    assert tree.list_to_array() == ["B"]
    tree.insert(0, "A")
    c, search_time, rotations, upwards_traversals, size_updates = tree.insert(2, "C")
    assert (search_time, rotations, upwards_traversals) == (2, 0, 0)
    assert size_updates in (0, 1)  # B's size update can be counted in either phase.
    assert tree.length() == 3
    assert tree.list_to_array() == ["A", "B", "C"]
    # Case 03 - Retrieve C from the root and the minimum.
    node, search_time = tree.retrieve(2)  # From the root: B -> C
    assert node is c and search_time == 2
    node, search_time = tree.finger_retrieve(2)  # From the first node: A -> B -> C
    assert node is c and search_time == 3

    # Case 04 - Finger-insert X in the middle.
    # After inserting X       After inserting a second B (B*)
    #        B                           B
    #       / \                         / \
    #      A   C                       A   C
    #       \                           \   \
    #        X                           X   B*
    x, search_time, rotations, upwards_traversals, size_updates = tree.finger_insert(1, "X")
    # The search visits A and its virtual right child. A and B grow in height.
    assert (search_time, rotations, upwards_traversals, size_updates) == (2, 0, 2, 0)
    assert tree.length() == 4
    assert tree.list_to_array() == ["A", "X", "B", "C"]
    assert tree.retrieve(1)[0] is x
    # Case 05 - Search for the first B and for a missing value.
    duplicate_b, _, _, _, _ = tree.insert(4, "B")
    assert tree.length() == 5
    assert tree.list_to_array() == ["A", "X", "B", "C", "B"]
    assert tree.search("B") == 2, "Search should find the first B"
    assert tree.search("Z") == -1, "Z is absent"
    # Case 06 - Delete B*, the right child of C, by node reference.
    tree.delete(duplicate_b)
    assert tree.length() == 4
    assert tree.list_to_array() == ["A", "X", "B", "C"]
    print("All student examples passed.")

if __name__ == "__main__":
    main()
