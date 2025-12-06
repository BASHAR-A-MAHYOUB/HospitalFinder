# app.py
import os
import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
from dotenv import load_dotenv

from graph import Graph, haversine

# ---------------- Load environment ----------------
load_dotenv()
CSV_PATH = os.getenv("HOSPITAL_DATASET", "hospitals.csv")
K_NEIGHBORS = int(os.getenv("NEAREST_NEIGHBORS", "4"))

# ---------------- LANGUAGE PACK ----------------
LANG = {
    "English": {
        "title": "Hospital Finder System",
        "choose_state": "Choose State:",
        "choose_city": "Choose City:",
        "your_loc": "Enter your location",
        "sel_ds": "Select hospital from dataset:",
        "enter_coords": "Or enter Latitude / Longitude:",
        "lat": "Latitude:",
        "lon": "Longitude:",
        "fill": "Fill coords from selected hospital",
        "nearest_btn": "Find Nearest Hospital",
        "nearest_title": "Nearest Hospitals",
        "choose_dest": "Choose destination hospital:",
        "shortest_btn": "Find Shortest Path",
        "show_list": "Show Hospital List",
        "no_coords": "No coordinates found. Enter or select a location.",
        "select_dest": "Please select a destination hospital.",
    },
    "Hindi": {
        "title": "अस्पताल खोज प्रणाली",
        "choose_state": "राज्य चुनें:",
        "choose_city": "शहर चुनें:",
        "your_loc": "अपना स्थान दर्ज करें",
        "sel_ds": "डेटासेट से अस्पताल चुनें:",
        "enter_coords": "या अक्षांश / देशांतर दर्ज करें:",
        "lat": "अक्षांश:",
        "lon": "देशांतर:",
        "fill": "चयनित अस्पताल से निर्देशांक भरें",
        "nearest_btn": "नज़दीकी अस्पताल खोजें",
        "nearest_title": "नज़दीकी अस्पताल",
        "choose_dest": "गंतव्य अस्पताल चुनें:",
        "shortest_btn": "सबसे छोटा मार्ग खोजें",
        "show_list": "अस्पताल सूची दिखाएँ",
        "no_coords": "निर्देशांक उपलब्ध नहीं। दर्ज करें या चुनें।",
        "select_dest": "कृपया गंतव्य अस्पताल चुनें।",
    },
    "Arabic": {
        "title": "نظام البحث عن المستشفيات",
        "choose_state": "اختر الولاية:",
        "choose_city": "اختر المدينة:",
        "your_loc": "أدخل موقعك",
        "sel_ds": "اختر مستشفى من القائمة:",
        "enter_coords": "أو أدخل خط العرض / خط الطول:",
        "lat": "خط العرض:",
        "lon": "خط الطول:",
        "fill": "ادخال الإحداثيات من المستشفى المحدد",
        "nearest_btn": "ابحث عن أقرب مستشفى",
        "nearest_title": "المستشفيات الأقرب",
        "choose_dest": "اختر المستشفى الهدف:",
        "shortest_btn": "ابحث عن أقصر طريق",
        "show_list": "عرض قائمة المستشفيات",
        "no_coords": "لا توجد إحداثيات. الرجاء الإدخال أو الاختيار.",
        "select_dest": "يرجى اختيار مستشفى الوجهة.",
    }
}

# ---------------- CSV LOAD HELPERS ----------------
def parse_location_coordinates(val):
    if pd.isna(val): return None, None
    s = str(val).strip()

    if "," in s:
        parts = [p.strip() for p in s.split(",")]
        if len(parts) >= 2:
            try:
                lat = float(parts[0])
                lon = float(parts[1])
                return lat, lon
            except:
                pass

    parts = s.replace("(", "").replace(")", "").split()
    if len(parts) >= 2:
        try:
            return float(parts[0]), float(parts[1])
        except:
            pass

    return None, None


def load_hospitals():
    df = pd.read_csv(CSV_PATH, low_memory=False)

    # Parse coordinates
    if "Location_Coordinates" in df.columns:
        lat_list, lon_list = [], []
        for v in df["Location_Coordinates"]:
            lat, lon = parse_location_coordinates(v)
            lat_list.append(lat)
            lon_list.append(lon)
        df["Latitude"] = lat_list
        df["Longitude"] = lon_list

    df = df.dropna(subset=["Latitude", "Longitude"]).reset_index(drop=True)

    # Find name column
    name_col = None
    for c in df.columns:
        if "hospital" in c.lower() and "name" in c.lower():
            name_col = c
            break
    if name_col is None:
        name_col = df.columns[0]

    df["node"] = df[name_col].astype(str)
    return df


# ---------------- GRAPH BUILDER ----------------
def build_graph_from_df(df):
    g = Graph()
    nodes = df["node"].tolist()
    coords = list(zip(df["Latitude"], df["Longitude"]))

    for n in nodes:
        g.add_node(n)

    for i in range(len(nodes)):
        dlist = []
        x1, y1 = coords[i]

        for j in range(len(nodes)):
            if i == j: continue
            x2, y2 = coords[j]
            dlist.append((haversine(x1, y1, x2, y2), nodes[j]))

        dlist.sort(key=lambda x: x[0])
        for dist, other in dlist[:K_NEIGHBORS]:
            g.add_edge(nodes[i], other, dist)

    return g


# ---------------- GUI CLASS ----------------
class HospitalFinderApp:
    def __init__(self, master):
        self.master = master
        self.lang = tk.StringVar(value="Arabic")

        try:
            self.df = load_hospitals()
        except Exception as e:
            messagebox.showerror("Error", str(e))
            master.destroy()
            return

        self.filtered_df = self.df.copy()
        self.city_df = self.df.copy()

        self.graph = build_graph_from_df(self.df)

        master.title(LANG[self.lang.get()]["title"])
        master.geometry("1200x700")

        # ---------------- LAYOUT ----------------
        top = ttk.Frame(master)
        top.pack(fill=tk.X, padx=6, pady=6)
        ttk.Label(top, text="Language:").pack(side=tk.RIGHT)
        lang_cb = ttk.Combobox(top, values=list(LANG.keys()), textvariable=self.lang, width=12, state="readonly")
        lang_cb.pack(side=tk.RIGHT, padx=6)
        lang_cb.bind("<<ComboboxSelected>>", self.update_ui)

        left = ttk.Frame(master, padding=10)
        left.pack(side=tk.LEFT, fill=tk.Y)

        right = ttk.Frame(master, padding=10)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # ---------- STATE ----------
        self.lbl_state = ttk.Label(left)
        self.lbl_state.pack(anchor="w")
        states = sorted(self.df["State"].dropna().unique())
        self.state_var = tk.StringVar()
        self.state_combo = ttk.Combobox(left, values=states, width=40, textvariable=self.state_var)
        self.state_combo.pack(anchor="w", pady=4)
        self.state_combo.bind("<<ComboboxSelected>>", self.on_state_selected)

        # ---------- CITY ----------
        self.lbl_city = ttk.Label(left)
        self.lbl_city.pack(anchor="w")
        self.city_var = tk.StringVar()
        self.city_combo = ttk.Combobox(left, values=[], width=40, textvariable=self.city_var)
        self.city_combo.pack(anchor="w", pady=4)
        self.city_combo.bind("<<ComboboxSelected>>", self.on_city_selected)

        # ---------- USER LOCATION ----------
        self.lbl_you = ttk.Label(left)
        self.lbl_you.pack(anchor="w", pady=(10,0))

        self.lbl_sel_ds = ttk.Label(left)
        self.lbl_sel_ds.pack(anchor="w")

        self.loc_var = tk.StringVar()
        self.loc_combo = ttk.Combobox(left, values=self.df["node"].tolist(), textvariable=self.loc_var, width=40)
        self.loc_combo.pack(anchor="w", pady=4)

        self.lbl_enter = ttk.Label(left)
        self.lbl_enter.pack(anchor="w")

        coord_frame = ttk.Frame(left)
        coord_frame.pack(anchor="w")
        self.lbl_lat = ttk.Label(coord_frame)
        self.lbl_lat.grid(row=0, column=0)
        self.ent_lat = ttk.Entry(coord_frame, width=12)
        self.ent_lat.grid(row=0, column=1, padx=6)

        self.lbl_lon = ttk.Label(coord_frame)
        self.lbl_lon.grid(row=0, column=2)
        self.ent_lon = ttk.Entry(coord_frame, width=12)
        self.ent_lon.grid(row=0, column=3, padx=6)

        self.btn_fill = ttk.Button(left, command=self.fill_coords)
        self.btn_fill.pack(anchor="w", pady=4)

        self.btn_nearest = ttk.Button(left, command=self.find_nearest)
        self.btn_nearest.pack(anchor="w", pady=4)

        ttk.Separator(left).pack(fill=tk.X, pady=7)

        # ---------- DESTINATION ----------
        self.lbl_dest = ttk.Label(left)
        self.lbl_dest.pack(anchor="w")

        self.dest_var = tk.StringVar()
        self.dest_combo = ttk.Combobox(left, values=self.df["node"].tolist(), textvariable=self.dest_var, width=40)
        self.dest_combo.pack(anchor="w", pady=4)

        self.btn_path = ttk.Button(left, command=self.find_path)
        self.btn_path.pack(anchor="w", pady=4)

        ttk.Separator(left).pack(fill=tk.X, pady=7)

        self.btn_list = ttk.Button(left, command=self.show_list)
        self.btn_list.pack(anchor="w", pady=4)

        # ---------- RIGHT AREA ----------
        self.right_frame = ttk.Frame(right)
        self.right_frame.pack(fill=tk.BOTH, expand=True)
        self.init_text_area()

        self.update_ui()

    # ---------------- UI Update ----------------
    def update_ui(self, e=None):
        L = LANG[self.lang.get()]
        self.master.title(L["title"])
        self.lbl_state.config(text=L["choose_state"])
        self.lbl_city.config(text=L["choose_city"])
        self.lbl_you.config(text=L["your_loc"])
        self.lbl_sel_ds.config(text=L["sel_ds"])
        self.lbl_enter.config(text=L["enter_coords"])
        self.lbl_lat.config(text=L["lat"])
        self.lbl_lon.config(text=L["lon"])
        self.btn_fill.config(text=L["fill"])
        self.btn_nearest.config(text=L["nearest_btn"])
        self.lbl_dest.config(text=L["choose_dest"])
        self.btn_path.config(text=L["shortest_btn"])
        self.btn_list.config(text=L["show_list"])

    # ---------------- Text area reset ----------------
    def init_text_area(self):
        for w in self.right_frame.winfo_children():
            w.destroy()
        self.text = tk.Text(self.right_frame)
        self.text.pack(fill=tk.BOTH, expand=True)
        self.text.insert(tk.END, "Results will appear here.")

    # ---------------- State filtering ----------------
    def on_state_selected(self, e=None):
        state = self.state_var.get()
        self.filtered_df = self.df[self.df["State"] == state]
        cities = sorted(self.filtered_df["District"].dropna().unique())
        self.city_combo["values"] = cities

    # ---------------- City filtering ----------------
    def on_city_selected(self, e=None):
        city = self.city_var.get()
        self.city_df = self.filtered_df[self.filtered_df["District"] == city]
        nodes = self.city_df["node"].tolist()

        self.loc_combo["values"] = nodes
        self.dest_combo["values"] = nodes

        self.graph = build_graph_from_df(self.city_df)

    # ---------------- Get coordinates ----------------
    def get_coords(self):
        lat = self.ent_lat.get().strip()
        lon = self.ent_lon.get().strip()
        if lat and lon:
            return float(lat), float(lon)

        sel = self.loc_var.get()
        row = self.city_df[self.city_df["node"] == sel]
        if row.empty:
            messagebox.showwarning("Error", LANG[self.lang.get()]["no_coords"])
            return None

        return float(row.iloc[0]["Latitude"]), float(row.iloc[0]["Longitude"])

    # ---------------- Fill coordinates ----------------
    def fill_coords(self):
        sel = self.loc_var.get()
        row = self.city_df[self.city_df["node"] == sel]
        if row.empty: return
        self.ent_lat.delete(0, tk.END)
        self.ent_lat.insert(0, row.iloc[0]["Latitude"])
        self.ent_lon.delete(0, tk.END)
        self.ent_lon.insert(0, row.iloc[0]["Longitude"])

    # ---------------- NEAREST HOSPITAL ----------------
    def find_nearest(self):
        coords = self.get_coords()
        if not coords: return

        ux, uy = coords
        data = self.city_df.copy()

        results = []
        for _, r in data.iterrows():
            d = haversine(ux, uy, r["Latitude"], r["Longitude"])
            results.append((d, r))

        results.sort(key=lambda x: x[0])

        for w in self.right_frame.winfo_children():
            w.destroy()

        label = ttk.Label(self.right_frame, text="Nearest Hospitals", font=("Arial", 12, "bold"))
        label.pack(anchor="w", pady=4)

        cols = ("Hospital", "Distance(km)", "State", "City")
        tree = ttk.Treeview(self.right_frame, columns=cols, show="headings")
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=200)

        tree.pack(fill=tk.BOTH, expand=True)

        for d, r in results[:10]:
            tree.insert("", tk.END, values=(r["node"], f"{d:.3f}", r["State"], r["District"]))

    # ---------------- SHORTEST PATH ----------------
    def find_path(self):
        dest = self.dest_var.get()
        if not dest:
            messagebox.showwarning("Warning", LANG[self.lang.get()]["select_dest"])
            return

        coords = self.get_coords()
        if not coords: return

        ux, uy = coords
        start = f"YOU({ux},{uy})"

        # Build new graph
        g = Graph()
        for n in self.graph.adj:
            g.add_node(n)
        for n in self.graph.adj:
            for nei, w in self.graph.adj[n]:
                g.add_edge(n, nei, w)

        # Connect "YOU"
        for _, r in self.city_df.iterrows():
            d = haversine(ux, uy, r["Latitude"], r["Longitude"])
            g.add_edge(start, r["node"], d)

        path, total = g.dijkstra(start, dest)

        for w in self.right_frame.winfo_children():
            w.destroy()

        label = ttk.Label(self.right_frame, text="Shortest Path (steps)", font=("Arial", 12, "bold"))
        label.pack(anchor="w", pady=6)

        cols = ("Step", "Node", "Distance from previous (km)")
        tree = ttk.Treeview(self.right_frame, columns=cols, show="headings")
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=260)

        tree.pack(fill=tk.BOTH, expand=True)

        # Save tree for click event
        self.tree = tree
        tree.bind("<ButtonRelease-1>", self.on_row_click)

        prev_lat, prev_lon = ux, uy

        for i, node in enumerate(path):
            if i == 0:
                tree.insert("", "end", values=(i+1, node, "-"))
            else:
                if node.startswith("YOU"):
                    d = 0
                else:
                    row = self.city_df[self.city_df["node"] == node]
                    lat, lon = row.iloc[0]["Latitude"], row.iloc[0]["Longitude"]
                    d = haversine(prev_lat, prev_lon, lat, lon)
                    prev_lat, prev_lon = lat, lon

                tree.insert("", "end", values=(i+1, node, f"{d:.3f}"))

        ttk.Label(self.right_frame, text=f"Total distance: {total:.3f} km",
                  font=("Arial", 11, "bold")).pack(anchor="w", pady=8)

    # -------------- CLICK EVENT SHOW POPUP --------------
    def on_row_click(self, event):
        selected = self.tree.focus()
        if not selected:
            return

        values = self.tree.item(selected, "values")
        if not values:
            return

        step, node, dist = values

        # Fetch coordinates
        if node.startswith("YOU("):
            coords = node.replace("YOU(", "").replace(")", "").split(",")
            lat, lon = coords
        else:
            row = self.city_df[self.city_df["node"] == node]
            lat = row.iloc[0]["Latitude"]
            lon = row.iloc[0]["Longitude"]

        msg = (
            f"Step: {step}\n"
            f"Hospital: {node}\n"
            f"Distance from previous: {dist} km\n"
            f"Latitude: {lat}\n"
            f"Longitude: {lon}\n"
        )

        messagebox.showinfo("Step Details", msg)

    # ---------------- LIST VIEW ----------------
    def show_list(self):
        w = tk.Toplevel()
        w.title("Hospital List")
        w.geometry("900x500")

        cols = ("Hospital", "Latitude", "Longitude", "State", "City")
        tree = ttk.Treeview(w, columns=cols, show="headings")
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=160)

        tree.pack(fill=tk.BOTH, expand=True)

        for _, r in self.city_df.iterrows():
            tree.insert("", "end",
                        values=(r["node"], r["Latitude"], r["Longitude"], r["State"], r["District"]))


# ---------------- Run App ----------------
if __name__ == "__main__":
    root = tk.Tk()
    app = HospitalFinderApp(root)
    root.mainloop()
