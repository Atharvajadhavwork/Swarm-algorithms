import pandas as pd

# load grid
grid = pd.read_csv("gazebo_grid_coords.csv")

# sort by rows
rows = sorted(grid['y'].unique())

path = []
step = 0

for i, row_y in enumerate(rows):

    row_cells = grid[grid['y'] == row_y].sort_values("x")

    # alternate direction each row
    if i % 2 == 1:
        row_cells = row_cells.iloc[::-1]

    for _, cell in row_cells.iterrows():

        path.append({
            "step": step,
            "cell_id": cell["cell_id"],
            "x": cell["x"],
            "y": cell["y"]
        })

        step += 1

path_df = pd.DataFrame(path)

print("Total path points:", len(path_df))

path_df.to_csv("gazebo_sweep_path.csv", index=False)

print("Sweep path generated.")