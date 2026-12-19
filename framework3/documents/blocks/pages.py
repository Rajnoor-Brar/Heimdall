"""A pages block's data (round 57 P1.1): a set's plot pages as the report placed them (Inputs.grids, by the block's id:
model.Grid a batch, its set's head over the first); None when the caller placed none."""


def fill(block, section, inputs):
    return list(inputs.grids.get(block.id) or []) or None
