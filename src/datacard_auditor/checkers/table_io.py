"""Build a :class:`Table` from a downloaded dataset.

Kept separate from the checkers so that checking logic never depends on Arrow, pandas, or the
network. Importing this module requires ``datasets``; the checkers and their tests do not.
"""

from __future__ import annotations

from pathlib import Path

from .base import Table

SUFFIX_SEPARATOR = "__"

# `save_to_disk` writes one directory per split, so a materialised download records its
# splits but not the builder configuration name. Only the default configuration is present
# locally, so any other name is refused rather than approximated.
AVAILABLE_CONFIGS: frozenset[str] = frozenset({"default"})


def slug_for(dataset_name: str) -> str:
    return dataset_name.replace("/", SUFFIX_SEPARATOR)


def table_for(dataset_name: str, raw_root: str | Path, config: str = "") -> Table:
    """Load a materialised dataset from ``pilot/datasets/raw/<slug>``.

    All splits are concatenated into one table, but every row keeps its split label so a
    claim can be restricted to ``train``, ``test``, ``red``, or any other named split.

    Args:
        dataset_name: Registry ``dataset_name``.
        raw_root: Directory holding the downloads.
        config: Repository configuration. Only the configuration actually materialised
            locally is available; requesting another raises rather than quietly loading
            the wrong data.

    Raises:
        FileNotFoundError: if the dataset has not been downloaded.
        ValueError: if a configuration other than the materialised one is requested.
    """
    from datasets import load_from_disk

    # Validate the requested config before touching any data, so an unavailable config is
    # refused rather than silently answered with the default configuration's data.
    if config and config not in AVAILABLE_CONFIGS:
        raise ValueError(
            f"config {config!r} is not materialised locally "
            f"(available: {sorted(AVAILABLE_CONFIGS)})"
        )

    raw_root = Path(raw_root)
    destination = raw_root / slug_for(dataset_name)
    if not destination.is_dir():
        raise FileNotFoundError(f"dataset not downloaded: {destination}")

    loaded = load_from_disk(str(destination))
    items = list(loaded.items()) if hasattr(loaded, "items") else [(None, loaded)]

    frames = {}
    split_labels: list[str] = []
    for split_name, dataset in items:
        frame = dataset.to_pandas()
        frames[str(split_name)] = frame
        split_labels.extend([str(split_name)] * len(frame))

    if len(frames) == 1:
        frame = next(iter(frames.values()))
    else:
        import pandas as pd

        frame = pd.concat(list(frames.values()), ignore_index=True)

    data = {str(name): list(frame[name]) for name in frame.columns}
    split_names = sorted(frames)
    return Table.from_dict(
        dataset_name,
        data,
        config=config or (split_names[0] if len(split_names) == 1 else "default"),
        split_labels=tuple(split_labels),
    )


__all__ = ["slug_for", "table_for"]
