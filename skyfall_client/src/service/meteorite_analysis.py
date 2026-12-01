import pandas as pd
from matplotlib.figure import Figure


def analyze_meteorites(meteorites: list[dict]) -> dict:
    frame = pd.DataFrame(meteorites)

    classes = frame.get("recclass", pd.Series(dtype="object"))
    classes = classes.fillna("Desconocido").astype(str).str.strip()
    classes = classes.replace("", "Desconocido")
    class_counts = [
        (str(name), int(count))
        for name, count in classes.value_counts().head(10).items()
    ]

    falls = frame.get("fall", pd.Series(dtype="object"))
    falls = falls.fillna("Desconocido").astype(str).str.strip()
    falls = falls.replace("", "Desconocido")
    fall_counts = {
        str(name): int(count) for name, count in falls.value_counts().items()
    }

    masses = pd.to_numeric(
        frame.get("mass (g)", pd.Series(dtype="float64")),
        errors="coerce",
    )
    positive_masses = masses[masses > 0]
    return {
        "total": len(frame),
        "class_counts": class_counts,
        "fall_counts": fall_counts,
        "positive_masses": positive_masses.tolist(),
        "mass_median": (
            float(positive_masses.median()) if not positive_masses.empty else None
        ),
        "mass_p99": (
            float(positive_masses.quantile(0.99))
            if not positive_masses.empty
            else None
        ),
        "missing_mass": int(masses.isna().sum()),
        "nonpositive_mass": int((masses <= 0).sum()),
    }


def create_meteorite_charts(summary: dict) -> tuple[Figure, Figure]:
    class_figure = Figure(figsize=(4.4, 2.9), dpi=100, facecolor="#ffffff")
    class_axis = class_figure.add_subplot(111)
    class_counts = summary["class_counts"]
    if class_counts:
        names, counts = zip(*reversed(class_counts))
        bars = class_axis.barh(names, counts, color="#377b83")
        class_axis.bar_label(bars, padding=4, fontsize=8)
    else:
        class_axis.text(0.5, 0.5, "No hay clases para mostrar", ha="center")
    class_axis.set_title("Meteoritos por clase")
    class_axis.set_xlabel("Registros")
    class_axis.spines[["top", "right", "left"]].set_visible(False)
    class_axis.grid(axis="x", color="#dce4e8", linewidth=0.8)
    class_axis.set_axisbelow(True)
    class_axis.tick_params(axis="y", length=0)
    class_figure.tight_layout()

    mass_figure = Figure(figsize=(4.4, 2.9), dpi=100, facecolor="#ffffff")
    mass_axis = mass_figure.add_subplot(111)
    positive_masses = summary["positive_masses"]
    mass_axis.set_xscale("log")
    if positive_masses:
        mass_axis.hist(
            positive_masses,
            bins=20,
            color="#d68a4a",
            edgecolor="#ffffff",
        )
        median = summary["mass_median"]
        p99 = summary["mass_p99"]
        mass_axis.axvline(
            median,
            color="#377b83",
            linewidth=1.5,
            label=f"Mediana: {median:,.1f} g",
        )
        mass_axis.axvline(
            p99,
            color="#1c3446",
            linestyle="--",
            linewidth=1.5,
            label=f"P99: {p99:,.1f} g",
        )
        mass_axis.legend(frameon=False, fontsize=8)
    else:
        mass_axis.text(
            0.5,
            0.5,
            "No hay masas positivas para mostrar",
            ha="center",
            va="center",
            transform=mass_axis.transAxes,
        )
    mass_axis.set_title("Distribución de masa")
    mass_axis.set_xlabel("Masa (g, escala logarítmica)")
    mass_axis.set_ylabel("Meteoritos")
    mass_axis.spines[["top", "right"]].set_visible(False)
    mass_axis.grid(axis="y", color="#dce4e8", linewidth=0.8)
    mass_axis.set_axisbelow(True)
    mass_figure.tight_layout()
    return class_figure, mass_figure
