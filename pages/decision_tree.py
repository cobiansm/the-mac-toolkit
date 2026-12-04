import os
import tkinter

from PIL import Image, ImageDraw, ImageTk

import ui
from decision_tree.evaluator import Evaluator
from decision_tree.preprocessing import CATEGORIES, Preprocessor
from decision_tree.tree import DecisionTree

DATA_PATH = os.path.join(ui.BASE_DIR, "decision_tree", "data", "Play_Voley_50_samples.csv")

BOARD_BOX = (40, 105, 600, 585)
PANEL_BOX = (620, 105, 930, 585)
TABS = ["tree", "classify", "evaluate"]

TEXT = "#ebfffa"
MUTED = "#a99bd6"
ERROR = "#ff4d4d"
OK = "#ffd75a"
DARK = "#1f2a24"
NODE = "#4b3aa8"
EDGE = "#4b3aa8"
PATH = "#ff9a3d"
CLASS_COLORS = {"Yes": "#3ddc84", "No": "#ff2a6a"}
HALF_H = 27         # half the height of a node box
FONT = ("Courier New", 11, "bold")
SMALL = ("Courier New", 10, "bold")

DROPDOWN_STYLE = dict(
    font=("Courier New", 11, "bold"), bg="#1e1650", fg=TEXT,
    activebackground="#ff2a6a", activeforeground="#ffffff",
    highlightthickness=3, highlightbackground=DARK,
    relief="flat", bd=0, cursor="hand2",
)
MENU_STYLE = dict(
    font=("Courier New", 11, "bold"), bg="#1e1650", fg=TEXT,
    activebackground="#ff2a6a", activeforeground="#ffffff", relief="flat", bd=0,
)

photos = {}
cvs = None
tab = "tree"

# data shared by the three tabs
prep = None
tree = None
example = {a: values[0] for a, values in CATEGORIES.items() if a != "PlayVoley"}
path = []           # nodes visited by the last classification
history = []        # (example, label) of the manual classifications
y_pred = []         # predictions of the test df
positions = {}      # id(node) -> (x, y)


def load_photos():
    photos["bg"] = ui.load_image("bg-end.jpg", size=(ui.W, ui.H))
    for name in TABS:
        photos["tab_" + name] = ui.load_image("tab-{}.png".format(name))
        photos["tab_" + name + "_on"] = ui.load_image("tab-{}-on.png".format(name))
        photos["tab_" + name + "_hover"] = ui.load_image(
            "tab-{}.png".format(name), width=photos["tab_" + name].width() + 10, pixel_art=True)
    for name in ("load-data", "classify", "evaluate"):
        photos[name] = ui.load_image("btn-{}.png".format(name))
        photos[name + "_hover"] = ui.load_image("btn-{}.png".format(name),
                                                width=photos[name].width() + 10, pixel_art=True)
    for name in ("dataset", "input", "metrics"):
        photos["lbl_" + name] = ui.load_image("lbl-{}.png".format(name))
    photos["panel"] = make_panel(PANEL_BOX[2] - PANEL_BOX[0], PANEL_BOX[3] - PANEL_BOX[1])


def make_panel(w, h):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, w - 1, h - 1), fill=(18, 12, 45, 205))
    d.rectangle((0, 0, w - 1, h - 1), outline=(31, 42, 36, 255), width=4)
    d.rectangle((4, 4, w - 5, h - 5), outline=(120, 100, 205, 255), width=2)
    return ImageTk.PhotoImage(img)


def button(x, y, name, on_click):
    photo = photos[name]
    item = ui.make_button(cvs, x + photo.width() / 2, y, photo, photos[name + "_hover"],
                          tag="btn_" + name, on_click=on_click)
    cvs.addtag_withtag("view", item)


def show(canvas, go_back):
    global cvs

    cvs = canvas
    ui.clear(cvs)
    if not photos:
        load_photos()

    cvs.create_image(ui.W / 2, ui.H / 2, image=photos["bg"])
    ui.make_back_button(cvs, go_back)
    show_tab(tab)


def show_tab(name):
    global tab

    tab = name
    cvs.delete("view")
    cvs.delete("tabs")
    for widget in cvs.winfo_children():
        widget.destroy()

    x = 440
    for t in TABS:
        key = "tab_" + t
        w = photos[key].width()
        on = photos[key + "_on"] if t == name else photos[key]
        hover = on if t == name else photos[key + "_hover"]
        item = ui.make_button(cvs, x + w / 2, 55, on, hover, tag="tab_" + t,
                              on_click=lambda t=t: show_tab(t))
        cvs.addtag_withtag("tabs", item)
        x += w + 10

    cvs.create_image(PANEL_BOX[0], PANEL_BOX[1], image=photos["panel"], anchor="nw", tag="view")
    {"tree": build_tree_tab, "classify": build_classify_tab, "evaluate": build_evaluate_tab}[name]()


def status_text(y):
    cvs.create_text(PANEL_BOX[0] + 22, y, text="", fill=TEXT, font=FONT, anchor="nw",
                    width=PANEL_BOX[2] - PANEL_BOX[0] - 44, tag=("view", "status"))


def set_status(text, color=TEXT):
    cvs.itemconfig("status", text=text, fill=color)


def draw_board():
    x0, y0, x1, y1 = BOARD_BOX
    cvs.create_rectangle(x0 - 5, y0 - 5, x1 + 4, y1 + 4, outline=DARK, width=4, tag="view")
    cvs.create_rectangle(x0 - 2, y0 - 2, x1 + 1, y1 + 1, fill="#ffffff", outline="#7864cd",
                         width=2, tag="view")


def board_message(text):
    cvs.create_text((BOARD_BOX[0] + BOARD_BOX[2]) / 2, (BOARD_BOX[1] + BOARD_BOX[3]) / 2,
                    text=text, fill=MUTED, font=FONT, tag="view")


# ---------- Tree drawing ----------

def depth(node):
    if "label" in node:
        return 0
    return 1 + max(depth(child) for child in node["children"].values())


def layout():
    # leaves take consecutive slots, a parent goes over the middle of its children
    positions.clear()
    levels = depth(tree.root) + 1
    leaves = []

    def walk(node, level):
        if "label" in node:
            leaves.append(node)
            x = len(leaves) - 1
        else:
            xs = [walk(child, level + 1) for child in node["children"].values()]
            x = (xs[0] + xs[-1]) / 2
        positions[id(node)] = (x, level)
        return x

    walk(tree.root, 0)
    x0, y0, x1, y1 = BOARD_BOX
    slot = (x1 - x0 - 20) / len(leaves)
    step = (y1 - y0 - 2 * HALF_H - 40) / max(1, levels - 1)
    for key, (x, level) in positions.items():
        positions[key] = (x0 + 10 + slot * (x + 0.5), y0 + HALF_H + 20 + step * level)
    return slot


def draw_tree():
    draw_board()
    if tree is None or tree.root is None:
        board_message("Press LOAD DATA")
        return

    slot = layout()
    box_w = min(124, slot - 2)
    on_path = {id(n) for n in path}

    def edges(node):
        if "label" in node:
            return
        px, py = positions[id(node)]
        for value, child in node["children"].items():
            cx, cy = positions[id(child)]
            highlight = id(node) in on_path and id(child) in on_path
            cvs.create_line(px, py + HALF_H, cx, cy - HALF_H, fill=PATH if highlight else EDGE,
                            width=6 if highlight else 3, tag="view")
            # the value goes closer to the child so sibling labels don't overlap
            mx = px + (cx - px) * 0.65
            my = py + HALF_H + (cy - HALF_H - py - HALF_H) * 0.65
            text = cvs.create_text(mx, my, text=value, fill=DARK, font=SMALL, tag="view")
            left, top, right, bottom = cvs.bbox(text)
            back = cvs.create_rectangle(left - 3, top - 1, right + 3, bottom + 1, fill="#ffffff",
                                        outline=PATH if highlight else EDGE, tag="view")
            cvs.tag_raise(text, back)
            edges(child)

    def nodes(node):
        x, y = positions[id(node)]
        outline = PATH if id(node) in on_path else DARK
        width = 4 if id(node) in on_path else 2
        if "label" in node:
            w = min(box_w, 90)
            cvs.create_rectangle(x - w / 2, y - HALF_H, x + w / 2, y + HALF_H,
                                 fill=CLASS_COLORS.get(node["label"], MUTED),
                                 outline=outline, width=width, tag="view")
            cvs.create_text(x, y - 8, text=node["label"], fill=DARK, font=FONT, tag="view")
            cvs.create_text(x, y + 9, text="n={}".format(node["samples"]), fill=DARK,
                            font=SMALL, tag="view")
            return
        cvs.create_rectangle(x - box_w / 2, y - HALF_H, x + box_w / 2, y + HALF_H, fill=NODE,
                             outline=outline, width=width, tag="view")
        cvs.create_text(x, y - 15, text=node["attribute"], fill=TEXT, font=FONT, tag="view")
        cvs.create_text(x, y + 1, text="gini {:.3f}".format(node["gini"]), fill=TEXT,
                        font=SMALL, tag="view")
        cvs.create_text(x, y + 16, text="n={}".format(node["samples"]), fill=TEXT,
                        font=SMALL, tag="view")
        for child in node["children"].values():
            nodes(child)

    edges(tree.root)
    nodes(tree.root)


# ---------- Tree tab ----------

def build_tree_tab():
    px0, py0 = PANEL_BOX[0], PANEL_BOX[1]
    draw_tree()
    cvs.create_image(px0 + 22, py0 + 30, image=photos["lbl_dataset"], anchor="w", tag="view")
    button(px0 + 22, py0 + 80, "load-data", on_load_data)
    cvs.create_text(px0 + 22, py0 + 115, text="", fill=TEXT, font=SMALL, anchor="nw",
                    tag=("view", "info"))
    draw_legend(px0 + 22, py0 + 335)
    status_text(py0 + 390)
    show_info()


def draw_legend(x, y):
    items = [("Decision node", NODE), ("Leaf: Yes", CLASS_COLORS["Yes"]),
             ("Leaf: No", CLASS_COLORS["No"])]
    for i, (name, color) in enumerate(items):
        yy = y + i * 18
        cvs.create_rectangle(x, yy, x + 12, yy + 12, fill=color, outline=DARK, width=2, tag="view")
        cvs.create_text(x + 20, yy + 6, text=name, fill=TEXT, font=SMALL, anchor="w", tag="view")


def show_info():
    if tree is None:
        set_status("Load the dataset to build the tree with the Gini index.")
        return
    data = prep.df
    counts = data[prep.target].value_counts()
    lines = ["Rows: {} (Yes {}, No {})".format(len(data), counts.get("Yes", 0), counts.get("No", 0)),
             "Train: {} | Test: {}".format(len(prep.train), len(prep.test)),
             "Root Gini: {:.3f}".format(tree.gini(prep.train)),
             "",
             "Gain at the root:"]
    gains = [(a, tree.gain(prep.train, a)) for a in prep.attributes]
    for attribute, gain in gains:
        mark = " <-" if attribute == tree.root.get("attribute") else ""
        lines.append("  {:<12}{:.3f}{}".format(attribute, gain, mark))
    cvs.itemconfig("info", text="\n".join(lines))


def on_load_data():
    # preprocessing (validation and random 80/20 split) and training
    global prep, tree, path, y_pred

    new_prep = Preprocessor()
    try:
        train, test = new_prep.run(DATA_PATH)
        new_tree = DecisionTree(new_prep.target)
        new_tree.fit(train, new_prep.attributes)
    except NotImplementedError:
        set_status("The decision tree is not implemented yet.", ERROR)
        return
    except Exception as e:
        set_status("Error loading the data: {}".format(e), ERROR)
        return

    prep, tree, path, y_pred = new_prep, new_tree, [], []
    history.clear()
    show_tab("tree")
    set_status("Data validated. Tree built with {} training rows.".format(len(train)), OK)


# ---------- Classify tab ----------

def build_classify_tab():
    px0, py0 = PANEL_BOX[0], PANEL_BOX[1]
    draw_tree()
    cvs.create_image(px0 + 22, py0 + 30, image=photos["lbl_input"], anchor="w", tag="view")

    for i, attribute in enumerate(example):
        y = py0 + 75 + i * 42
        cvs.create_text(px0 + 22, y, text=attribute, fill=TEXT, font=FONT, anchor="w", tag="view")
        var = tkinter.StringVar(value=example[attribute])
        menu = tkinter.OptionMenu(cvs, var, *CATEGORIES[attribute],
                                  command=lambda value, a=attribute: on_input_change(a, value))
        menu.config(**DROPDOWN_STYLE)
        menu["menu"].config(**MENU_STYLE)
        cvs.create_window(px0 + 150, y, window=menu, anchor="w", width=136, height=32, tag="view")

    button(px0 + 22, py0 + 255, "classify", on_classify)
    cvs.create_text(px0 + 22, py0 + 290, text="", fill=TEXT, font=FONT, anchor="nw",
                    tag=("view", "result"))
    cvs.create_text(px0 + 22, py0 + 316, text="", fill=MUTED, font=SMALL, anchor="nw",
                    tag=("view", "log"))
    status_text(py0 + 425)
    show_history()
    if tree is None:
        set_status("First click on LOAD DATA in the TREE tab.", ERROR)
    else:
        set_status("Choose the conditions and press CLASSIFY.")


def on_input_change(attribute, value):
    global path
    example[attribute] = value
    if path:
        path = []
        show_tab("classify")


def walk_path(node):
    # same route as tree.predict, keeping the visited nodes
    visited = [node]
    while "label" not in node:
        value = example.get(node["attribute"])
        if value not in node["children"]:
            break
        node = node["children"][value]
        visited.append(node)
    return visited


def on_classify():
    global path
    if tree is None:
        set_status("First click on LOAD DATA in the TREE tab.", ERROR)
        return
    try:
        label = tree.predict(dict(example))
    except Exception as e:
        set_status("Error classifying: {}".format(e), ERROR)
        return

    path = walk_path(tree.root)
    history.append((dict(example), label))
    show_tab("classify")
    route = " -> ".join("{}={}".format(n["attribute"], example[n["attribute"]])
                        for n in path if "label" not in n)
    set_status("Route: {}".format(route), OK)


def show_history():
    if not history:
        return
    label = history[-1][1]
    cvs.itemconfig("result", text="Play voley: {}".format(label),
                   fill=CLASS_COLORS.get(label, TEXT))
    lines = ["{}. {}\n   -> {}".format(i + 1, " ".join(e.values()), lbl)
             for i, (e, lbl) in enumerate(history)]
    cvs.itemconfig("log", text="\n".join(lines[-2:]))


# ---------- Evaluate tab ----------

COLUMNS = [("#", 8), ("Outlook", 40), ("Temp.", 130), ("Humidity", 205), ("Wind", 310),
           ("Real", 380), ("Predicted", 440)]


def build_evaluate_tab():
    px0, py0 = PANEL_BOX[0], PANEL_BOX[1]
    draw_test_table()
    cvs.create_image(px0 + 22, py0 + 30, image=photos["lbl_metrics"], anchor="w", tag="view")
    button(px0 + 22, py0 + 80, "evaluate", on_evaluate)
    cvs.create_text(px0 + 22, py0 + 118, text="", fill=TEXT, font=FONT, anchor="nw",
                    tag=("view", "metrics"))
    status_text(py0 + 410)
    if y_pred:
        show_metrics()
    elif tree is None:
        set_status("First click on LOAD DATA in the TREE tab.", ERROR)
    else:
        set_status("Press EVALUATE to classify the test rows.")


def draw_test_table():
    x0, y0 = BOARD_BOX[0] + 10, BOARD_BOX[1] + 22
    cvs.create_rectangle(BOARD_BOX[0] - 5, BOARD_BOX[1] - 5, BOARD_BOX[2] + 4, BOARD_BOX[3] + 4,
                         outline=DARK, width=4, tag="view")
    cvs.create_rectangle(BOARD_BOX[0] - 2, BOARD_BOX[1] - 2, BOARD_BOX[2] + 1, BOARD_BOX[3] + 1,
                         fill="#1e1650", outline="#7864cd", width=2, tag="view")
    for name, dx in COLUMNS:
        cvs.create_text(x0 + dx, y0, text=name, fill=MUTED, font=FONT, anchor="w", tag="view")
    cvs.create_line(x0, y0 + 16, BOARD_BOX[2] - 10, y0 + 16, fill="#7864cd", width=2, tag="view")
    if prep is None:
        board_message("No test data yet")
        return

    for i, row in enumerate(prep.test.to_dict("records")):
        y = y0 + 38 + i * 30
        predicted = y_pred[i] if y_pred else "-"
        if not y_pred:
            color = TEXT
        else:
            color = CLASS_COLORS["Yes"] if predicted == row[prep.target] else ERROR
        values = [i + 1, row["Outlook"], row["Temperature"], row["Humidity"], row["Wind"],
                  row[prep.target], predicted]
        for (name, dx), value in zip(COLUMNS, values):
            cvs.create_text(x0 + dx, y, text=str(value), fill=color, font=SMALL, anchor="w",
                            tag="view")


def on_evaluate():
    # classify the test rows and compare them with the real classes
    global y_pred
    if tree is None:
        set_status("First click on LOAD DATA in the TREE tab.", ERROR)
        return
    try:
        y_pred = [tree.predict(row) for row in prep.test.to_dict("records")]
    except Exception as e:
        set_status("Error classifying: {}".format(e), ERROR)
        return
    show_tab("evaluate")


def show_metrics():
    evaluator = Evaluator(prep.test[prep.target], y_pred)
    tp, fn, fp, tn = evaluator.counts()
    lines = ["Confusion matrix",
             "           Predicted",
             "           Yes    No",
             "Real Yes  {:>4}  {:>4}".format(tp, fn),
             "Real No   {:>4}  {:>4}".format(fp, tn),
             "",
             "Accuracy     {:.2%}".format(evaluator.accuracy()),
             "Precision    {:.2%}".format(evaluator.precision()),
             "Sensitivity  {:.2%}".format(evaluator.sensitivity()),
             "Specificity  {:.2%}".format(evaluator.specificity())]
    cvs.itemconfig("metrics", text="\n".join(lines), font=SMALL)
    hits = tp + tn
    set_status("{} out of {} test rows correct.".format(hits, len(y_pred)),
               OK if hits == len(y_pred) else TEXT)
