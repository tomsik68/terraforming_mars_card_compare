import marimo

__generated_with = "0.17.8"
app = marimo.App()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Custom Interactive Upset Plot

    This notebook builds a custom Upset plot from scratch using Altair. It composes three charts that are linked together interactively:

    1.  **Set Size Plot (Left):** A horizontal bar chart showing the total size of each set.
    2.  **Intersection Size Plot (Top):** A vertical bar chart showing the size of each unique intersection.
    3.  **Intersection Matrix (Bottom):** A dot-and-line plot showing which sets are part of each intersection.

    Click on a set bar (left) or an intersection bar (top) to see the plots highlight.
    """)
    return


@app.cell
def _():
    import pandas as pd
    import numpy as np
    import altair as alt
    return alt, np, pd


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 1. Setup Data

    First, we simulate raw data and then process it into the three DataFrames needed for our plots.
    """)
    return


@app.cell
def _(np, pd):
    def setup_data():
        """
        1. Simulate raw data.
        2. Process it into the three DataFrames needed for plotting.
        """
        # 1. SIMULATE RAW DATA
        # We create a DataFrame where each row is an item and columns are
        # booleans indicating set membership.
        np.random.seed(42)
        data_size = 200
        set_cols = ['Analytics', 'Marketing', 'Sales', 'Support']

        data = {
            'id': range(data_size),
            'Analytics': np.random.choice([True, False], data_size, p=[0.4, 0.6]),
            'Marketing': np.random.choice([True, False], data_size, p=[0.5, 0.5]),
            'Sales':     np.random.choice([True, False], data_size, p=[0.3, 0.7]),
            'Support':   np.random.choice([True, False], data_size, p=[0.6, 0.4]),
        }
        raw_df = pd.DataFrame(data)

        # 2. PROCESS FOR PLOTTING

        # PLOT 1: Set Sizes
        # This is just the sum of each boolean column.
        set_sizes_df = raw_df[set_cols].sum().reset_index()
        set_sizes_df.columns = ['set', 'size']
        # Define a stable sort order for the Y-axis
        set_order = sorted(set_cols)

        # PLOTS 2 & 3: Intersection Data
        # We group by the set columns to find the size of each unique intersection.
        intersection_data_df = (
            raw_df.groupby(set_cols)
            .size()
            .reset_index(name='size')
        )
        # Filter out the "empty set" (all False)
        intersection_data_df = intersection_data_df[
            intersection_data_df[set_cols].any(axis=1)
        ]
        # Sort by size (descending) to make the plot readable
        intersection_data_df = intersection_data_df.sort_values(
            'size', ascending=False
        )
        # Create a unique, stable ID for each intersection for the X-axis
        intersection_data_df['intersection_id'] = range(len(intersection_data_df))
        # Define a stable sort order for the X-axis
        intersection_order = intersection_data_df['intersection_id'].tolist()


        # PLOT 3: Matrix Data
        # We need to "melt" the intersection data from wide to long format,
        # which is what Altair prefers for the dot plot matrix.
        matrix_data_df = intersection_data_df.melt(
            id_vars=['intersection_id', 'size'],
            value_vars=set_cols,
            var_name='set',
            value_name='in_intersection', # This will be True or False
        )

        return (
            set_cols,
            set_order,
            set_sizes_df,
            intersection_order,
            intersection_data_df,
            matrix_data_df,
        )
    return (setup_data,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 2. Setup Selections

    Define the Altair selections that will link the charts.
    """)
    return


@app.cell
def _(alt):
    def setup_selections():
        """
        Define the interactive selections that will link the charts.
        """
        # Selection for clicking on a set (from the left chart)
        set_sel = alt.selection_point(
            fields=['set'], name='set_selector'
        )

        # Selection for clicking on an intersection (from the top chart)
        intersect_sel = alt.selection_point(
            fields=['intersection_id'], name='intersect_selector'
        )

        return set_sel, intersect_sel
    return (setup_selections,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 3. Plotting Functions

    Define a function for each of the three component plots.
    """)
    return


@app.cell
def _(alt):
    def plot_1_set_sizes(set_order, set_sizes_df, set_sel):
        """
        Plot 1: The horizontal bar chart for individual set sizes.
        """
        set_sizes_chart = (
            alt.Chart(set_sizes_df)
            .mark_bar()
            .encode(
                x=alt.X('size:Q', title='Total Set Size'),
                # We use the predefined sort order to ensure alignment
                y=alt.Y('set:N', title='Set', sort=set_order, axis=alt.Axis(title=None)),
                color=alt.condition(
                    set_sel, alt.value('steelblue'), alt.value('lightgray')
                ),
                tooltip=['set', 'size'],
            )
            .add_params(set_sel) # This chart broadcasts the set_sel
            .properties(
                title='Set Sizes',
                width=200, 
                height=len(set_order) * 25 # Make height dependent on set count
            )
        )
        return set_sizes_chart
    return (plot_1_set_sizes,)


@app.cell
def _(alt):
    def plot_2_intersection_sizes(set_cols, intersection_order, intersection_data_df, intersect_sel):
        """
        Plot 2: The vertical bar chart for intersection sizes.
        """
        intersection_size_chart = (
            alt.Chart(intersection_data_df)
            .mark_bar()
            .encode(
                # We use the predefined sort order to ensure alignment
                x=alt.X(
                    'intersection_id:O',
                    title=None,
                    axis=None,
                    sort=intersection_order,
                ),
                y=alt.Y('size:Q', title='Intersection Size'),
                color=alt.condition(
                    intersect_sel, alt.value('steelblue'), alt.value('lightgray')
                ),
                tooltip=['size'] + set_cols,
            )
            .add_params(intersect_sel) # This chart broadcasts the intersect_sel
            .properties(
                title='Intersection Sizes',
                height=200,
                # Use alt.Step(20) to ensure the width of bars matches
                # the matrix columns exactly.
                width=alt.Step(20),
            )
        )
        return intersection_size_chart
    return (plot_2_intersection_sizes,)


@app.cell
def _(alt):
    def plot_3_matrix(set_order, intersection_order, matrix_data_df, set_sel, intersect_sel):
        """
        Plot 3: The intersection matrix (dots and lines).
        This chart *receives* selections from the other two.
        """
        # Base chart for the matrix
        base_matrix = alt.Chart(matrix_data_df).encode(
            # Use predefined sort orders for alignment
            x=alt.X(
                'intersection_id:O',
                axis=None,
                sort=intersection_order
            ),
            y=alt.Y('set:N', axis=None, sort=set_order),
        )

        # Layer 1: The connecting lines
        matrix_lines = base_matrix.mark_line(strokeWidth=2).encode(
            # Group points by intersection_id to draw vertical lines
            detail='intersection_id:O',
            # Highlight line based on intersection selection
            color=alt.condition(
                intersect_sel, alt.value('steelblue'), alt.value('lightgray')
            ),
        )

        # Layer 2: The dots
        matrix_dots = base_matrix.mark_circle(size=100).encode(
            # Highlight dot based on set selection
            color=alt.condition(set_sel, alt.value('steelblue'), alt.value('black')),
            # Only show dots that are True (in_intersection)
            opacity=alt.condition(
                'datum.in_intersection', alt.value(1.0), alt.value(0.0)
            ),
            tooltip=['set', 'in_intersection']
        )

        # Combine the layers
        matrix_chart = (
            (matrix_lines + matrix_dots)
            .properties(
                # Match the width of the bar chart above
                width=alt.Step(20),
                # Match the height of the set size chart
                height=len(set_order) * 25
            )
        )

        return matrix_chart
    return (plot_3_matrix,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 4. Combine Plots

    This function assembles the final layout from the three components and a blank spacer.
    """)
    return


@app.cell
def _(alt):
    def combine_plots(chart_1, chart_2, chart_3):
        """
        Combine all three plots into the final Upset layout.
        We use a blank spacer in the top-left to align everything.
        """
        # Get the properties from the real charts to make a perfect spacer
        spacer_width = chart_1.width
        spacer_height = chart_2.height

        blank_spacer = (
            alt.Chart()
            .mark_rect(opacity=0)
            .properties(width=spacer_width, height=spacer_height, title="Set Membership") # Main title
        )

        # Assemble the grid
        top_row = alt.hconcat(
            blank_spacer, 
            chart_2
        )

        bottom_row = alt.hconcat(
            chart_1, 
            chart_3
        )

        final_plot = (
            alt.vconcat(top_row, bottom_row)
            .resolve_scale(x='shared') # Share X-axis between spacer and plot_2
        )

        return final_plot
    return (combine_plots,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 5. Execute and Display

    Now, we run all the functions to generate the data and charts, combine them, and display the final result.
    """)
    return


@app.cell
def _(
    combine_plots,
    plot_1_set_sizes,
    plot_2_intersection_sizes,
    plot_3_matrix,
    setup_data,
    setup_selections,
):
    # 1. Setup Data
    (
        set_cols,
        set_order,
        set_sizes_df,
        intersection_order,
        intersection_data_df,
        matrix_data_df,
    ) = setup_data()

    # 2. Setup Selections
    set_sel, intersect_sel = setup_selections()

    # 3. Create each plot
    plot1 = plot_1_set_sizes(set_order, set_sizes_df, set_sel)

    plot2 = plot_2_intersection_sizes(
        set_cols, intersection_order, intersection_data_df, intersect_sel
    )

    plot3 = plot_3_matrix(
        set_order, intersection_order, matrix_data_df, set_sel, intersect_sel
    )

    # # 4. Combine the plots
    final_upset_plot = combine_plots(plot1, plot2, plot3)

    # # 5. Display the final chart
    final_upset_plot
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    """)
    return


@app.cell
def _():
    # Optionally, save the chart to an HTML file
    # output_filename = 'upset_plot.html'
    # final_upset_plot.save(output_filename)
    return


@app.cell
def _():
    import marimo as mo
    return (mo,)


if __name__ == "__main__":
    app.run()
