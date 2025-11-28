import marimo

__generated_with = "0.18.1"
app = marimo.App(width="full")


@app.cell(hide_code=True)
def _():
    import sys
    import json
    import requests
    import warnings
    from io import StringIO

    import marimo as mo
    import polars as pl
    import numpy as np

    import matplotlib.pyplot as plt
    return StringIO, mo, pl, plt, requests, sys, warnings


@app.cell
async def _(sys, warnings):
    import asyncio

    github_url = "https://adamkubovic.github.io/card_compare"

    # The 'pyodide' check is good! It ensures this block only runs in the browser.
    if "pyodide" in sys.modules:
        import micropip

        try:
            # Run the installation asynchronously
            await micropip.install(f"{github_url}/upsetplot-0.10.dev1-py3-none-any.whl")
            print("'upsetplot' installed successfully.")
        except Exception as e:
            print(f"Failed to install 'upsetplot'. Error: {e}")
            print("Check the browser console for a detailed traceback.")

    # 2. Import
    from upsetplot import UpSet, from_memberships, plot

    # 3. Silence Warnings
    warnings.filterwarnings(
        "ignore", 
        category=FutureWarning, 
        module="upsetplot"
    )
    return from_memberships, github_url, plot


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # Terraforming Cards - Statistics 📊🔬
    """)
    return


@app.cell
def _(github_url, requests):
    requests.get(f"{github_url}/cards_data.json")
    return


@app.cell
def _(StringIO, github_url, pl, requests):
    # 1. Create DataFrame
    # Polars handles lists of dicts natively

    df = pl.read_json(StringIO(requests.get(f"{github_url}/cards_data.json")))

    # 2. Re-formatting columns
    df = (
        df.with_columns(
            expansions=pl.col("expansion")
            .fill_null("vanilla")
            .str.replace("-icon", ""),
            card_tags=pl.col("card_tags").list.eval(
                pl.element().str.replace("tag-", "")
            ),
            card_vp=pl.col("card_vp").fill_null(0),
        )
        .with_columns(
            card_tags=pl.when(pl.col("card_tags").list.len() == 0)
            .then(pl.concat_list(pl.lit("none")))
            .otherwise(pl.col("card_tags"))
        )
        .drop("expansion")
        .drop_nulls(subset=["card_cost", "card_title"])
    )
    return (df,)


@app.cell(hide_code=True)
def _(df, mo, pl):
    expansion_selector = mo.ui.multiselect(options=df['expansions'].unique(), 
                                           label='Filter by Expansions  (Select to Include)', 
                                           value=['vanilla', 'prelude', 'promo', 'turmoil', 'venus', 'colonies', 'prelude2'],
                                          full_width=True)

    unique_tags = (
        df.select(pl.col("card_tags").explode())
        .unique()
        .drop_nulls()
        .sort("card_tags")
        .to_series()
        .to_list()
    )

    # 2. Create the Multiselect Widget
    # I set the default value to [] (nothing selected)
    tag_selector = mo.ui.multiselect(
        options=unique_tags,
        label="Filter by Tags (Select to Include)",
        full_width=True,
        value=unique_tags
    )

    mo.hstack([expansion_selector, tag_selector], justify='start', gap=5)
    return (expansion_selector,)


@app.cell(hide_code=True)
def _(df, expansion_selector, from_memberships, pl):
    # 3. Filtering
    df_filtered = df.filter(pl.col('expansions').is_in(expansion_selector.value))

    # TODO: Adjust the filtering also via tags, card VP or Cost
    # TODO: Somehow enforce the coloring 
    # TODO: Add the nice plot with binary outcome to see how the tags interact or cost or something
    # TODO: Start thinking of deploying it to the GitHub pages
    # TODO: Add slider for how many rows to be show or add the min sub size te

    # 4. Converting to UpSet eligible format
    df_pandas = df_filtered.to_pandas()
    df_upset = from_memberships(df_pandas['card_tags'], data=df_pandas)
    return (df_upset,)


@app.cell(hide_code=True)
def _(df_upset):
    # --- Pre-formatting code for supervenn ---
    color_map = {
        "wild": "#FF6347",
        "animal": "#67893d",
        "city": "#a5a5a4",
        "jovian": "#fae1af",
        "microbe": "#ece445",
        "power": "#831f82",
        "plant": "#83bc3f",
        "venus": "#63c4f9",
        "science": "#ededed",
        "earth": "#4169E1",
        "event": "#ffd612",
        "space": "#2d2d2d",
        "building": "#9c6a3d",
        "none": "#445760",
    }

    # Create a list of colors ordered by the 'labels' list
    custom_colors = [color_map[label] for label in df_upset.index.names]
    return


@app.cell(hide_code=True)
def _(df_upset, mo, plot, plt):
    fig = plt.figure(figsize=(20, 10))
    upset_plot = plot(
        df_upset,
        fig=fig,
        element_size=None,
        show_counts=True,
        orientation="horizontal",
        min_subset_size=5,
        show_percentages=True,
        with_lines=False,
        sort_by="cardinality",
        sort_categories_by="-cardinality",
    )
    mo.mpl.interactive(plt.gcf())
    return


@app.cell
def _():
    # fig_2 = plt.figure(figsize=(20, 10))
    # upset = UpSet(
    #     df_upset,
    #     element_size=None,
    #     show_counts=True,
    #     orientation="horizontal",
    #     min_subset_size=5,
    #     show_percentages=True,
    #     with_lines=False,
    #     sort_by="cardinality",
    #     sort_categories_by="-cardinality",
    # )
    # upset.add_catplot(value="card_vp", kind="strip")
    # upset.plot()

    # mo.mpl.interactive(plt.gcf())
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
