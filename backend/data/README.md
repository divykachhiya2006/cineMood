# Local catalog data

Run the acquisition and analysis commands from the backend directory. The
project README includes setup and authentication instructions.

- `cache/` holds KaggleHub downloads.
- `raw/movies/` and `raw/series/` hold immutable copies of validated CSV files.
  Each current.json manifest identifies the active snapshot, checksum, source,
  source version or date, UTC retrieval date and license metadata. Movies are
  from the Kaggle snapshot; series are adapted from the TVMaze show index.
- `processed/dataset_profile.json` contains measured distributions and per-file
  quality statistics. See the generated charts in the project docs directory.

The data directory contents are ignored by Git except for this guide. Acquisition
runs only when invoked by the download command.
