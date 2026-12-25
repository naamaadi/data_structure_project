"""Experiments 1 and 2 of Part B (questions 2-6). Not part of the submitted code.

    python experiments.py --quick          short trial run with small sizes
    python experiments.py -q 2             question 2, all five structures
    python experiments.py -q 3 -s A B C    question 3, only the trees
    python experiments.py -q 2 --plot-only redraw the graphs from saved tables

Tables (CSV) and graphs (PNG) are written to the results folder.
"""

import argparse
import csv
import gc
import random
from pathlib import Path
from time import perf_counter

from TreeList import TreeList

STRUCTURES = {
    "A": "A: tree, root search",
    "B": "B: tree, finger search",
    "C": "C: lazy tree, finger search",
    "array": "Array",
    "linked": "Linked list",
}
COLORS = {
    "A": "#257de0", "B": "#f47230", "C": "#00b894",
    "array": "#f2a600", "linked": "#ee7fac",
}
MARKERS = {"A": "o", "B": "s", "C": "^", "array": "D", "linked": "v"}
TITLES = {
    2: "Question 2: experiment 1, fixed n",
    3: "Question 3: insertions at the beginning",
    4: "Question 4: insertions at the end",
    5: "Question 5: insertions at random indices",
    6: "Question 6: experiment 2, random insertions and deletions",
}
TREE_COLUMNS = ["גובה העץ", "מספר הגלגולים", 'סה"כ שינויי הגובה', "עידכוני size"]
OPS, MS = "זמן ריצה (בפעולות)", "זמן ריצה (במילישניות)"
NOT_RUN = "לא הורץ"


# --- The two simple list implementations ---

class ArrayList:
    """A Python list is an array: insert and delete shift every later cell."""

    def __init__(self):
        self.cells = []

    def insert(self, i, value):
        self.cells.insert(i, value)

    def delete(self, i):
        del self.cells[i]


class LinkedNode:
    __slots__ = ("value", "next")

    def __init__(self, value, next_node):
        self.value = value
        self.next = next_node


class LinkedList:
    """Singly linked list with pointers to the first and last nodes."""

    def __init__(self):
        self.head = None
        self.tail = None
        self.length = 0

    def insert(self, i, value):
        if i == 0:
            self.head = LinkedNode(value, self.head)
            if self.length == 0:
                self.tail = self.head
        elif i == self.length:
            self.tail.next = LinkedNode(value, None)
            self.tail = self.tail.next
        else:
            prev = self.head
            for _ in range(i - 1):
                prev = prev.next
            prev.next = LinkedNode(value, prev.next)
        self.length += 1

    def delete(self, i):
        if i == 0:
            self.head = self.head.next
            if self.length == 1:
                self.tail = None
        else:
            prev = self.head
            for _ in range(i - 1):
                prev = prev.next
            prev.next = prev.next.next
            if i == self.length - 1:
                self.tail = prev
        self.length -= 1


# A plan is (indices, pairs): first insert at every index in indices, then for
# every (i, d) in pairs insert at i and delete the item at d.

def array_operations(plan):
    """Count the cells passed or changed, plus 1 for each operation."""
    indices, pairs = plan
    k = len(indices)
    total = sum(size - i + 2 for size, i in enumerate(indices))
    # Inserting into k items touches cells i..k. Deleting from the resulting
    # k+1 items touches cells d..k.
    return total + sum((k - i + 2) + (k - d + 2) for i, d in pairs)


def linked_operations(plan):
    """Count the nodes passed, including the new or deleted one, plus 1 each."""
    def insertion(size, i):
        passed = 1 if 0 < i == size else i    # the end is reached through tail
        return passed + 2

    indices, pairs = plan
    k = len(indices)
    total = sum(insertion(size, i) for size, i in enumerate(indices))
    return total + sum(insertion(k, i) + (d + 2) for i, d in pairs)


# --- One run ---

def experiment_1(n, i):
    """The insertion index of each iteration."""
    return list(range(i)) + [i] * (n - i)


def run(name, plan):
    """Carry out the plan. Return (tree columns, operations, ms)."""
    indices, pairs = plan
    gc.collect()
    gc.disable()    # keep garbage collection pauses out of the measurement
    try:
        if name in ("A", "B", "C"):
            tree = TreeList(name == "C")
            insert = tree.insert if name == "A" else tree.finger_insert
            retrieve = tree.retrieve if name == "A" else tree.finger_retrieve
            search = rotations = heights = sizes = 0
            start = perf_counter()
            for i in indices:
                _, s, r, h, u = insert(i, "x")
                search += s
                rotations += r
                heights += h
                sizes += u
            for i, d in pairs:
                _, s, r, h, u = insert(i, "x")
                search += s
                rotations += r
                heights += h
                sizes += u
                # delete needs the node itself, so its search is counted too.
                node, s = retrieve(d)
                search += s
                tree.delete(node)
            ms = (perf_counter() - start) * 1000
            columns = [tree.get_height(), rotations, heights, sizes]
            return columns, search + rotations + heights + sizes, ms

        items = ArrayList() if name == "array" else LinkedList()
        insert, delete = items.insert, items.delete
        start = perf_counter()
        for i in indices:
            insert(i, "x")
        for i, d in pairs:
            insert(i, "x")
            delete(d)
        ms = (perf_counter() - start) * 1000
        count = array_operations if name == "array" else linked_operations
        return [], count(plan), ms
    finally:
        gc.enable()


# --- Questions ---

def doubling(first, limit):
    values = []
    while first <= limit:
        values.append(first)
        first *= 2
    return values


def rows_of(question, max_n):
    """Return the first column's name and its values."""
    if question == 2:
        return "i", doubling(3, max_n // 4)
    return "n", doubling(5, max_n)


def plan_for(question, x, max_n, repeat):
    if question == 2:
        return experiment_1(max_n, x), []
    if question == 3:
        return experiment_1(x, 0), []
    if question == 4:
        return list(range(x)), []
    # The seed makes all five structures receive the same random indices.
    rng = random.Random(f"{x}/{repeat}")
    if question == 5:
        return [rng.randint(0, k) for k in range(x)], []
    # Question 6: insertion indices are 0..half. The insertion makes the size
    # half + 1, so deletion indices are also 0..half.
    half = x // 2
    return ([rng.randint(0, k) for k in range(half)],
            [(rng.randint(0, half), rng.randint(0, half)) for _ in range(half)])


def table_path(folder, question, name):
    return folder / f"q{question}_{name}.csv"


def run_table(question, name, args):
    """Run one structure and save its table after every row."""
    x_name, values = rows_of(question, args.max_n)
    is_tree = name in ("A", "B", "C")
    header = [x_name] + (TREE_COLUMNS if is_tree else []) + [OPS, MS]
    repeats = args.repeats if question in (5, 6) else 1
    ms_per_operation = 0

    with open(table_path(args.out, question, name), "w",
              newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        for x in values:
            if not is_tree:
                # Predict from the previous row, to avoid starting endless runs.
                count = array_operations if name == "array" else linked_operations
                operations = sum(count(plan_for(question, x, args.max_n, r))
                                 for r in range(repeats)) / repeats
                minutes = operations * ms_per_operation * repeats / 60000
                if minutes > args.max_minutes:
                    writer.writerow([x, round(operations, 1), NOT_RUN])
                    file.flush()
                    print(f"  {name}: {x_name}={x} skipped, about {minutes:.0f} minutes",
                          flush=True)
                    continue

            results = [run(name, plan_for(question, x, args.max_n, r))
                       for r in range(repeats)]
            rows = [columns + [operations, ms] for columns, operations, ms in results]
            means = rows[0] if repeats == 1 else [
                sum(column) / repeats for column in zip(*rows)]
            ms_per_operation = means[-1] / means[-2]
            writer.writerow([x] + [round(m, 1) for m in means[:-1]] + [round(means[-1], 3)])
            file.flush()
            print(f"  {name}: {x_name}={x} done in {means[-1]:.1f} ms", flush=True)


# --- Graphs ---

def read_times(path):
    with open(path, newline="", encoding="utf-8-sig") as file:
        rows = [r for r in csv.reader(file)][1:]
    rows = [r for r in rows if r[-1] != NOT_RUN]
    return [int(r[0]) for r in rows], [float(r[-1]) for r in rows]


def draw(question, series, path, log_y):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 5))
    for name, (xs, ys) in series.items():
        ax.plot(xs, ys, color=COLORS[name], marker=MARKERS[name],
                linewidth=2, markersize=6, label=STRUCTURES[name])
    if question == 2 or log_y:
        ax.set_xscale("log", base=2)
    if log_y:
        ax.set_yscale("log")
    else:
        ax.set_ylim(bottom=0)
    ax.set_xlabel("i" if question == 2 else "n")
    ax.set_ylabel("Running time (ms)" + (", log scale" if log_y else ""))
    title = TITLES[question]
    if len(series) == 1:
        title += "\n" + STRUCTURES[next(iter(series))]
    else:
        ax.legend(frameon=False)
    ax.set_title(title, loc="left")
    ax.grid(color="#e5e5e5", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def draw_question(question, folder):
    """Draw one graph per structure, and one comparing all saved tables."""
    series = {}
    for name in STRUCTURES:
        path = table_path(folder, question, name)
        if path.exists():
            xs, ys = read_times(path)
            if xs:
                series[name] = (xs, ys)
                draw(question, {name: (xs, ys)}, folder / f"q{question}_{name}.png", False)
    if len(series) > 1:
        draw(question, series, folder / f"q{question}_all.png", True)


def main():
    parser = argparse.ArgumentParser(description="Run experiments 1 and 2 (questions 2-6).")
    parser.add_argument("-q", "--questions", type=int, nargs="+",
                        choices=(2, 3, 4, 5, 6), default=[2, 3, 4, 5, 6])
    parser.add_argument("-s", "--structures", nargs="+",
                        choices=list(STRUCTURES), default=list(STRUCTURES))
    parser.add_argument("--max-n", type=int, default=400_000)
    parser.add_argument("--repeats", type=int, default=20,
                        help="random runs per row in questions 5 and 6")
    parser.add_argument("--max-minutes", type=float, default=20,
                        help="skip array/linked rows predicted to take longer")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--quick", action="store_true",
                        help="small sizes, saved to results_quick")
    parser.add_argument("--plot-only", action="store_true")
    args = parser.parse_args()
    if args.quick:
        args.max_n, args.repeats = 4000, 3
    args.out = args.out or Path("results_quick" if args.quick else "results")

    # An older TreeList updates left-spine sizes even when is_lazy is True.
    lazy = TreeList(True)
    if any(lazy.finger_insert(0, "x")[4] for _ in range(50)):
        raise SystemExit("This TreeList.py is not lazy yet; results for C would be wrong.")

    args.out.mkdir(parents=True, exist_ok=True)
    for question in args.questions:
        print(TITLES[question], flush=True)
        if not args.plot_only:
            for name in args.structures:
                run_table(question, name, args)
        draw_question(question, args.out)
    print(f"Saved in {args.out.resolve()}")


if __name__ == "__main__":
    main()
