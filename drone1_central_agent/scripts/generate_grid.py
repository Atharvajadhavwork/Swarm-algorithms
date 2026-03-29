import pandas as pd
import numpy as np

# world bounds
x_min = -10
x_max = 10
y_min = -50
y_max = 50

resolution = 0.25

x_vals = np.arange(x_min + resolution/2, x_max, resolution)
y_vals = np.arange(y_min + resolution/2, y_max, resolution)

grid = []

cell_id = 0

for y in y_vals:
    for x in x_vals:

        grid.append({
            "cell_id": cell_id,
            "x": round(x,3),
            "y": round(y,3),
            "visited": 0
        })

        cell_id += 1

df = pd.DataFrame(grid)

print("Total cells:", len(df))

df.to_csv("gazebo_grid_coords.csv", index=False)

print("Grid CSV generated")