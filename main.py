import marimo

__generated_with = "0.17.8"
app = marimo.App(width="full")


@app.cell(hide_code=True)
def _():
    import time
    import json
    import requests
    import marimo as mo
    import polars as pl
    import numpy as np

    from shutil import which
    from bs4 import BeautifulSoup, NavigableString, Tag
    from playwright.async_api import async_playwright

    import matplotlib.pyplot as plt
    from upsetplot import UpSet, from_memberships, plot

    import warnings

    # Silence FutureWarnings specifically from the upsetplot library
    warnings.filterwarnings(
        "ignore", 
        category=FutureWarning, 
        module="upsetplot"
    )
    return (
        BeautifulSoup,
        NavigableString,
        Tag,
        async_playwright,
        from_memberships,
        mo,
        pl,
        plot,
        plt,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # Terraforming Cards - Statistics 📊🔬
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # 1) Extracting the Cards from Website
    """)
    return


@app.cell(hide_code=True)
async def _(BeautifulSoup, async_playwright):
    # 0. Retrieving the Website content
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        await page.goto("https://terraforming-mars.herokuapp.com/cards")
        # Wait for specific text to ensure cards are rendered
        await page.wait_for_selector("text=Project Cards") 

        # Get the rendered HTML
        html = await page.content()
        await browser.close()

        # Now use Soup as usual
        soup = BeautifulSoup(html, "html.parser")
    return (soup,)


@app.cell(hide_code=True)
def _():
    # 1. Helper functions (Keep these exactly as they are)
    def get_text(element, selector):
        el = element.select_one(selector)
        return el.get_text(strip=True) if el else None

    def get_specific_class(element, selector, exclude_list):
        el = element.select_one(selector)
        if not el:
            return None
        # Return the first class found that isn't in the exclude list
        return next((c for c in el.get("class", []) if c not in exclude_list), None)

    def get_tags(element, selector, exclude_class):
        tags = element.select(selector)
        return [
            c for tag in tags for c in tag.get("class", []) if c != exclude_class
        ]
    return get_specific_class, get_tags, get_text


@app.cell(hide_code=True)
def _(get_specific_class, get_tags, get_text, soup):
    # 2. The Main Extraction Loop
    card_data_list = []
    card_boxes = soup.select("div.cardbox")

    for card in card_boxes:
        title_selector = "div.card-title > div.card-title, div.card-title"

        extracted_info = {
            "card_cost": get_text(card, ".card-cost"),
            "card_title": get_text(card, title_selector),
            "card_tags": get_tags(card, ".card-tags .card-tag", "card-tag"),

            # --- FIX START ---
            # Selector changed to '.project-icon' based on your hierarchy
            # Exclude list changed to ignore the generic 'project-icon' class
            "expansion_icon": get_specific_class(
                card, 
                ".project-icon", 
                ["project-icon"] 
            ),
            # --- FIX END ---

            # Bonus: I added VP since it was in your hierarchy log (.card-points)
            "card_vp": get_text(card, ".card-points")
        }

        card_data_list.append(extracted_info)
    return (card_data_list,)


@app.cell(hide_code=True)
def _(NavigableString, Tag):
    def print_simple_hierarchy(element, indent=0):
        # Create indentation
        space = "  " * indent

        # Build the identifier string (Tag + Classes)
        class_str = f".{'.'.join(element.get('class'))}" if element.get('class') else ""
        print(f"{space}<{element.name}>{class_str}")

        for child in element.children:
            if isinstance(child, Tag):
                print_simple_hierarchy(child, indent + 1)
            elif isinstance(child, NavigableString):
                text = str(child).strip()
                if text:
                    print(f"{space}  -- \"{text[:40]}...\"")

    # # Run it
    # _card = soup.select("div.cardbox")[0]
    # print_simple_hierarchy(_card)
    return


@app.cell(hide_code=True)
def _(card_data_list, pl):
    # 1. Create DataFrame
    # Polars handles lists of dicts natively
    df = pl.DataFrame(card_data_list)

    # 2. Re-formatting columns
    df = (
        df.with_columns(
            expansions=pl.col("expansion_icon")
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
        .drop("expansion_icon")
        .drop_nulls(subset=["card_cost", "card_title"])
    )
    return (df,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # 2) Creating UpsetPlot
    """)
    return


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


@app.cell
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


if __name__ == "__main__":
    app.run()
