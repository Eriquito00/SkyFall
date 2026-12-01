import tkinter as tk
from tkinter import filedialog, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from src.view.table_data import pagination_status, table_data_from_result


class SkyFallApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SkyFall")
        self.geometry("1050x760")
        self.minsize(850, 620)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=3)
        self.rowconfigure(2, weight=2)

        self._controller = None
        self._buttons = {}
        self._chart_canvases = []
        self._build_header()
        self._build_notebook()
        self._build_result_panel()
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)
        self._on_tab_changed()
        self.protocol("WM_DELETE_WINDOW", self._close)

    def _build_header(self):
        header = ttk.Frame(self, padding=8)
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text="SkyFall · Catálogo de meteoritos").pack(
            anchor="w"
        )

    def _build_notebook(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.grid(row=1, column=0, sticky="nsew", padx=8, pady=4)
        self._build_home_tab()
        self._build_list_tab()
        self._build_lookup_tab()
        self._build_create_tab()
        self._build_delete_tab()
        self._build_analysis_tab()

    def _build_home_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        self.home_tab = frame
        ttk.Label(frame, text="Resumen de la API").pack(anchor="w", pady=(0, 8))
        ttk.Label(frame, text="Meteoritos registrados").pack(anchor="w")
        self.home_count = ttk.Label(frame, text="Cargando...")
        self.home_count.pack(anchor="w", pady=(0, 8))
        ttk.Label(frame, text="Documentación").pack(anchor="w")
        self.home_docs = ttk.Label(frame, text="")
        self.home_docs.pack(anchor="w", pady=(0, 8))
        self.home_message = ttk.Label(frame, text="Cargando...", wraplength=800)
        self.home_message.pack(anchor="w")
        self.notebook.add(frame, text="Inicio")

    def _build_list_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        filters = ttk.Frame(frame)
        filters.pack(anchor="w", pady=(0, 8))
        self.page_entry = self._add_entry(filters, "Página", "1")
        self.limit_entry = self._add_entry(filters, "Límite", "25")
        self._buttons["list"] = ttk.Button(
            frame,
            text="Consultar lista",
        )
        self._buttons["list"].pack(anchor="w")
        self.notebook.add(frame, text="GET /meteorites")

    def _build_lookup_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        self.lookup_id_entry = self._add_entry(frame, "ID")
        self._buttons["lookup"] = ttk.Button(
            frame,
            text="Consultar",
        )
        self._buttons["lookup"].pack(anchor="w")
        self.notebook.add(frame, text="GET por ID")

    def _build_create_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        fields = ttk.Frame(frame)
        fields.pack(fill="x", anchor="w")
        fields.columnconfigure(0, weight=1)
        fields.columnconfigure(1, weight=1)
        self.create_fields = {}
        field_specs = (
            ("name", "Nombre *", None),
            ("nametype", "Tipo *", ("Valid", "Relict")),
            ("recclass", "Clase *", None),
            ("fall", "Caída *", ("Fell", "Found")),
            ("mass", "Masa (g)", None),
            ("year", "Año", None),
            ("reclat", "Latitud *", None),
            ("reclong", "Longitud *", None),
        )
        for index, (key, label, options) in enumerate(field_specs):
            self.create_fields[key] = self._add_entry(
                fields,
                label,
                options=options,
                column=index % 2,
                row=(index // 2) * 2,
            )
        self._buttons["create"] = ttk.Button(
            frame,
            text="Crear meteorito",
        )
        self._buttons["create"].pack(anchor="w", pady=(6, 0))
        self.notebook.add(frame, text="POST")

    def _build_delete_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        self.delete_id_entry = self._add_entry(frame, "ID")
        self._buttons["delete"] = ttk.Button(
            frame,
            text="Eliminar meteorito",
        )
        self._buttons["delete"].pack(anchor="w")
        self.notebook.add(frame, text="DELETE")

    def _build_analysis_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(2, weight=1)

        self._buttons["analysis"] = ttk.Button(
            frame,
            text="Actualizar gráficos",
        )
        self._buttons["analysis"].grid(row=0, column=0, sticky="w")
        self._buttons["csv"] = ttk.Button(
            frame,
            text="Descargar CSV completo",
            command=self._choose_csv_destination,
        )
        self._buttons["csv"].grid(row=0, column=0, sticky="w", padx=(150, 0))
        self.analysis_summary = ttk.Label(
            frame,
            text="",
        )
        self.analysis_summary.grid(row=1, column=0, sticky="w", pady=6)

        content = ttk.Frame(frame)
        content.grid(row=2, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)
        self.chart_frames = {}
        for column, key in enumerate(("classes", "masses")):
            panel = ttk.Frame(content, padding=2)
            panel.grid(row=0, column=column, sticky="nsew")
            panel.columnconfigure(0, weight=1)
            panel.rowconfigure(0, weight=1)
            self.chart_frames[key] = panel
            ttk.Label(
                panel,
                text="Pulsa «Actualizar gráficos»",
                anchor="center",
            ).grid(row=0, column=0, sticky="nsew")

        self._build_fall_summary(frame)
        self.notebook.add(frame, text="Análisis")

    def _build_fall_summary(self, parent):
        self.fall_table = ttk.Treeview(
            parent,
            columns=("fall", "count"),
            show="headings",
            height=3,
        )
        self.fall_table.heading("fall", text="Tipo de caída")
        self.fall_table.heading("count", text="Registros")
        self.fall_table.column("fall", width=150, anchor="w")
        self.fall_table.column("count", width=90, anchor="e")
        self.fall_table.grid(row=3, column=0, sticky="w", pady=(6, 0))

    def _add_entry(
        self,
        parent,
        label,
        default="",
        options=None,
        column=0,
        row=None,
    ):
        if row is None:
            ttk.Label(parent, text=label).pack(anchor="w", pady=(0, 3))
            if options is None:
                field = ttk.Entry(parent, width=28)
            else:
                field = ttk.Combobox(
                    parent,
                    values=options,
                    state="readonly",
                    width=25,
                )
                field.set(options[0])
            field.pack(anchor="w", pady=(0, 8))
        else:
            ttk.Label(parent, text=label).grid(
                row=row,
                column=column,
                sticky="w",
                padx=(0, 12),
                pady=(0, 3),
            )
            if options is None:
                field = ttk.Entry(parent, width=32)
            else:
                field = ttk.Combobox(
                    parent,
                    values=options,
                    state="readonly",
                    width=29,
                )
                field.set(options[0])
            field.grid(
                row=row + 1,
                column=column,
                sticky="ew",
                padx=(0, 12),
                pady=(0, 8),
            )
        if default and options is None:
            field.insert(0, default)
        return field

    def _build_result_panel(self):
        frame = ttk.LabelFrame(self, text="Resultado", padding=6)
        self.result_panel = frame
        frame.grid(row=2, column=0, sticky="nsew", padx=8, pady=(4, 8))
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)
        self.status_label = ttk.Label(frame, text="Cargando GET /...")
        self.status_label.grid(row=0, column=0, sticky="w", pady=(0, 4))

        self.result_table = ttk.Treeview(frame, show="headings", height=10)
        vertical = ttk.Scrollbar(
            frame,
            orient="vertical",
            command=self.result_table.yview,
        )
        horizontal = ttk.Scrollbar(
            frame,
            orient="horizontal",
            command=self.result_table.xview,
        )
        self.result_table.configure(
            yscrollcommand=vertical.set,
            xscrollcommand=horizontal.set,
        )
        self.result_table.grid(row=1, column=0, sticky="nsew")
        vertical.grid(row=1, column=1, sticky="ns")
        horizontal.grid(row=2, column=0, sticky="ew")

    def _on_tab_changed(self, _event=None):
        if self.notebook.select() == str(self.home_tab):
            self.result_panel.grid_remove()
        else:
            self.result_panel.grid()

    def connect_controller(self, controller):
        self._controller = controller
        self._buttons["list"].configure(
            command=lambda: controller.list_meteorites(
                self.page_entry.get(),
                self.limit_entry.get(),
            )
        )
        self._buttons["lookup"].configure(
            command=lambda: controller.get_meteorite(
                self.lookup_id_entry.get()
            )
        )
        self._buttons["create"].configure(
            command=lambda: controller.create_meteorite(
                {
                    key: field.get()
                    for key, field in self.create_fields.items()
                }
            )
        )
        self._buttons["delete"].configure(
            command=lambda: controller.delete_meteorite(
                self.delete_id_entry.get()
            )
        )
        self._buttons["analysis"].configure(command=controller.load_analysis)

    def show_home(self, result):
        if "error" in result:
            self.home_count.configure(text="")
            self.home_docs.configure(text="")
            self.home_message.configure(text=result["error"])
            return

        data = result.get("data", result)
        count = data.get("registers_count")
        self.home_count.configure(
            text=f"{count:,}" if isinstance(count, int) else str(count or "")
        )
        self.home_docs.configure(text=data.get("api_documentation", ""))
        self.home_message.configure(text=result.get("message", ""))

    def show_result(self, result):
        columns, rows = table_data_from_result(result)
        if not columns:
            columns = ["Resultado"]
        self.result_table.delete(*self.result_table.get_children())
        self.result_table.configure(columns=columns)
        for column in columns:
            self.result_table.heading(column, text=column)
            self.result_table.column(
                column,
                width=min(max(len(column) * 11, 90), 240),
                minwidth=70,
                stretch=True,
                anchor="w",
            )
        for row in rows:
            self.result_table.insert("", "end", values=row)
        if isinstance(result, dict) and "error" in result:
            self.show_status("Error en la solicitud")
        elif isinstance(result, dict) and isinstance(result.get("items"), list):
            self.show_status(pagination_status(result))
        else:
            self.show_status(f"{len(rows)} resultado(s)")

    def show_analysis(self, summary, figures):
        self.analysis_summary.configure(
            text=(
                f"{summary['total']:,} registros; "
                f"{summary['missing_mass']} masas ausentes; "
                f"{summary['nonpositive_mass']} masas no positivas "
                "excluidas del gráfico"
            )
        )
        for item in self.fall_table.get_children():
            self.fall_table.delete(item)
        for fall, count in sorted(summary["fall_counts"].items()):
            self.fall_table.insert("", "end", values=(fall, count))

        for canvas in self._chart_canvases:
            canvas.get_tk_widget().destroy()
        self._chart_canvases.clear()

        for key, title, filename, figure in (
            ("classes", "Guardar clases PNG", "clases", figures[0]),
            ("masses", "Guardar masas PNG", "masas", figures[1]),
        ):
            panel = self.chart_frames[key]
            for child in panel.winfo_children():
                child.destroy()
            canvas = FigureCanvasTkAgg(figure, master=panel)
            canvas.draw()
            canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
            self._chart_canvases.append(canvas)
            ttk.Button(
                panel,
                text=title,
                command=lambda chart=figure, name=filename: self._save_chart(
                    chart, name
                ),
            ).grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.show_status("Análisis actualizado")

    def show_status(self, message):
        self.status_label.configure(text=message)

    def _choose_csv_destination(self):
        destination = filedialog.asksaveasfilename(
            parent=self,
            title="Descargar catálogo completo",
            defaultextension=".csv",
            initialfile="meteoritos.csv",
            filetypes=(("Archivo CSV", "*.csv"),),
        )
        if destination and self._controller is not None:
            self._controller.export_all_csv(destination)

    def _save_chart(self, figure, chart_name):
        destination = filedialog.asksaveasfilename(
            parent=self,
            title="Guardar gráfico",
            defaultextension=".png",
            initialfile=f"meteoritos_{chart_name}.png",
            filetypes=(("Imagen PNG", "*.png"),),
        )
        if destination:
            try:
                figure.savefig(destination, dpi=150, bbox_inches="tight")
            except OSError as error:
                self.show_result({"error": f"No se pudo guardar el gráfico: {error}"})
            else:
                self.show_status(f"Gráfico guardado: {destination}")

    def _close(self):
        if self._controller is not None:
            self._controller.shutdown()
        self.destroy()
