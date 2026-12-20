"""Part A starter for the AVL tree list assignment.

Use Python 3.15.2. Complete the constructors and implement each method
marked with pass. Keep the supplied method
signatures and fields. You may add helper methods and fields.
"""

# username1 - naamaa1
# id1       - 326245321
# name1     - Naama Adi
# username2 - lianbartal
# id2       - 325717080
# name2     - Lian Bar-Tal


class AVLNode:
    """A real AVL node or the shared virtual node."""

    def __init__(self, value: str | None):
        """Store value and initialize the node's links, height, and size."""
        self.value = value
        self.left = None
        self.right = None
        self.parent = None
        self.height = -1
        self.size = 0
        # TODO Set the links, height, and size for your real and virtual nodes.

    def is_real_node(self) -> bool:
        """Return True for a real node and False for the virtual node."""
        return self.value is not None


class TreeList:
    """A zero-indexed list backed by an AVL tree.

    Eager trees maintain every subtree size. Lazy trees may leave the stored
    sizes on the left spine stale and use the finger methods for indexed
    retrieval and insertion.
    """

    def __init__(self, is_lazy: bool):
        """Initialize an empty tree with one shared virtual node."""
        # is_lazy is True for a lazy tree and False for an eager (not lazy) tree.
        self.is_lazy = is_lazy
        self.virtual_node = AVLNode(None)
        self.root = self.virtual_node
        self._first = None
        self._last = None
        self._size = 0


    def _update_height(self, node: AVLNode):
        left_h = node.left.height if node.left is not None and node.left.is_real_node() else -1
        right_h = node.right.height if node.right is not None and node.right.is_real_node() else -1
        node.height = 1 + max(left_h, right_h)

    def _update_size(self, node: AVLNode):
        left_size = node.left.size if node.left is not None and node.left.is_real_node() else 0
        right_size = node.right.size if node.right is not None and node.right.is_real_node() else 0
        node.size = 1 + left_size + right_size

    def _balance_factor(self, node: AVLNode):
        left_h = node.left.height if node.left is not None and node.left.is_real_node() else -1
        right_h = node.right.height if node.right is not None and node.right.is_real_node() else -1
        return left_h - right_h

    def _rotate_left(self, node: AVLNode):
        new_root = node.right
        if new_root is None or not new_root.is_real_node():
            raise ValueError("Left rotation requires a real right child")

        parent = node.parent
        mid = new_root.left

        node.right = mid
        if mid is not None and mid.is_real_node():
            mid.parent = node

        new_root.left = node
        node.parent = new_root

        new_root.parent = parent
        if parent is None:
            self.root = new_root
        elif parent.left is node:
            parent.left = new_root
        else:
            parent.right = new_root

        self._update_height(node)
        self._update_height(new_root)
        self._update_size(node)
        self._update_size(new_root)

        return new_root

    def _rotate_right(self, node: AVLNode):
        new_root = node.left
        if new_root is None or not new_root.is_real_node():
            raise ValueError("Right rotation requires a real left child")

        parent = node.parent
        mid = new_root.right

        node.left = mid
        if mid is not None and mid.is_real_node():
            mid.parent = node

        new_root.right = node
        node.parent = new_root

        new_root.parent = parent
        if parent is None:
            self.root = new_root
        elif parent.left is node:
            parent.left = new_root
        else:
            parent.right = new_root

        self._update_height(node)
        self._update_height(new_root)
        self._update_size(node)
        self._update_size(new_root)

        return new_root

    def _successor(self, node : AVLNode):
        #Case 1 : node has right son
        if node.right is not None:
            curr = node.right
            while curr.left is not None:
                curr = curr.left
            return curr

        #Case 2 : node doesn't have right son
        curr = node
        parent = node.parent
        while parent and curr == parent.right:
            curr = parent
            parent= parent.parent

        return parent


    def _predecessor(self, node : AVLNode):
        #Case 1 : node has left son
        if node.left is not None:
            curr = node.left
            while curr.right is not None:
                curr = curr.right
            return curr

        #Case 2 : node doesn't have left son
        curr = node
        parent = node.parent
        while parent and curr == parent.left:
            curr = parent
            parent = parent.parent

        return parent

    def length(self) -> int:
        """Return the number of items."""
        return self._size

    def _path_node_count(self, start: AVLNode, target: AVLNode) -> int:
        """Count nodes on the simple path between start and target, including both."""
        distances: dict[AVLNode, int] = {}
        curr = start
        distance = 0

        while curr is not None and curr.is_real_node():
            distances[curr] = distance
            curr = curr.parent
            distance += 1

        curr = target
        target_distance = 0
        while curr is not None and curr not in distances:
            curr = curr.parent
            target_distance += 1

        if curr is None:
            raise ValueError("Nodes are not in the same tree")

        return distances[curr] + target_distance + 1

    def retrieve(self, i: int) -> tuple[AVLNode | None, int]:
        """Return (node, search_time), searching from the root.

        For an invalid index, return None as the node and count the path
        through the virtual gap. An empty tree has search_time 1.
        """
        #Edge case : Empty tree
        if self.root is None or not self.root.is_real_node():
            return (None, 1)
        
        #Case 1 : i is not in expected range
        if i < 0 or i >=self.root.size:
            curr = self.root
            nodes_visited = 0
            while curr is not None and curr.is_real_node():
                nodes_visited += 1
                
                #Sub-case 1.a : i < 0 - failed search to leftmost son
                if i < 0:
                    curr = curr.left
                #Sub-case 1.b : i >= list length - failed search to rightmost son
                else:
                    curr = curr.right
            
            #for failed search - nodes visited (edges + 1) + 1
            return (None, nodes_visited + 1)
        
        # Case 2 : i is in valid range
        curr = self.root
        nodes_visited = 0
        while curr is not None and curr.is_real_node():
            nodes_visited += 1
            left_size = curr.left.size if curr.left is not None and curr.left.is_real_node() else 0
            if i < left_size:
                curr = curr.left
            elif i == left_size:
                #succesful search
                return (curr, nodes_visited)
            else:
                i -= left_size + 1
                curr = curr.right
        
        #failed search
        return (None, nodes_visited + 1)

    def finger_retrieve(self, i: int) -> tuple[AVLNode | None, int]:
        """Return (node, search_time) for index i, starting at the first node.

        Use the same conventions as retrieve for missing indices and empty trees.
        """
        #Edge case : Empty tree
        if self._first is None or not self._first.is_real_node():
            return (None, 1)
        #Case 1 : i is not in expected range
        #Sub-case 1.a : i < 0 - failed search to leftmost son (starting in leftmost son)
        if i < 0:
            return (None, 2)   

        #Sub-case 1.b : i >= list length - failed search starting in first to last
        curr = self._first
        # In lazy mode, the minimum's stored size may be wrong. It has no
        # real left child, so its size is one plus its right subtree's size.
        if self.is_lazy:
            right_size = curr.right.size if curr.right is not None and curr.right.is_real_node() else 0
            curr.size = 1 + right_size

            prev_size = curr.size
        
        if i >= self._size:    
            #ascend to root
            while curr.parent is not None and curr.parent.is_real_node():
                parent = curr.parent
                
                #handling is lazy size calculations
                if self.is_lazy and parent.left is curr:
                    right_size = parent.right.size if parent.right is not None and parent.right.is_real_node() else 0
                    parent.size = 1 + prev_size + right_size
                curr = parent
                prev_size = curr.size
            
            #descend down rightmose route
            while curr.right is not None and curr.right.is_real_node():
                curr = curr.right
            return (None, self._path_node_count(self._first,curr) + 1)

        #Case 2 - i is in valid range. climb from first until subtree size >= i
        offset = i
        while curr.parent is not None and curr.parent.is_real_node():
            parent = curr.parent
            
            if self.is_lazy and parent.left is curr:
                right_size = parent.right.size if parent.right is not None and parent.right.is_real_node() else 0
                parent.size = 1 + prev_size + right_size
            
            if parent.right is curr:
                left_size = parent.left.size if parent.left is not None and parent.left.is_real_node() else 0
                offset += left_size + 1
            
            curr = parent
            prev_size = curr.size
            
            if curr.size > offset:
                break

        last_real_node = curr
        #Descend inside finger tree
        while curr is not None and curr.is_real_node():
            last_real_node = curr
            left_size = curr.left.size if curr.left is not None and curr.left.is_real_node() else 0
        
            if offset < left_size:
                curr = curr.left
            elif offset == left_size:
                return (curr, self._path_node_count(self._first, curr))
            else:
                offset -= left_size + 1
                curr = curr.right


        return (None, self._path_node_count(self._first,last_real_node) + 1)
        

    def insert(self, i: int, s: str) -> tuple[AVLNode, int, int, int, int]:
        """Insert value s at index i, starting the search at the root.

        Return (node, search_time, rotations, upwards_traversals, size_updates).
        The node in the result is the newly inserted node.
        """
        pass

    def finger_insert(self, i: int, s: str) -> tuple[AVLNode, int, int, int, int]:
        """Insert value s at index i, starting the search at the first node.

        Return the same five items as insert.
        """
        pass

    def delete(self, x: AVLNode):
        """Delete the given node by reference."""

        pass

    def _in_order(self, node: AVLNode | None, process) -> bool:
        # Base case: empty or virtual node - no need to perform process, so continue.
        if node is None or not node.is_real_node():
            return True

        # Left subtree case: stop immediately if a match/halt happened on the left.
        if not self._in_order(node.left, process):
            return False

        # Current node case: apply process. if it requests a halt, skip the right subtree.
        if not process(node):
            return False

        # Right subtree case: propagate whether traversal should continue from the right.
        return self._in_order(node.right, process)
    def list_to_array(self) -> list[str]:
        """Return values in index order."""
        output_array = []
        self._in_order(self.root, lambda node: output_array.append(node.value) or True)
        return output_array


    def first(self) -> AVLNode | None:
        """Return the first node, or None if empty."""
        return self._first

    def last(self) -> AVLNode | None:
        """Return the last node, or None if empty."""
        return self._last

    def get_root(self) -> AVLNode | None:
        """return the root of the tree"""
        return self.root

    def get_height(self) -> int:
        """Return the tree height, or -1 if empty."""
        return self.root.height

    def search(self, val: str) -> int:
        """Return the first index containing val, or -1 if absent."""
        index = 0
        final = -1
        def search_index(node):
            nonlocal final, index
            if node.value == val:
                final = index
                return False
            index += 1
            return True
        self._in_order(self.root, search_index)
        return final



