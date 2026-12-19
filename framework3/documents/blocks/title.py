"""A title block's data (round 43 P5.1): its title, subtitle and kicker, the block's own over the inputs'."""


def fill(block, section, inputs):
    said = {"title": block.title or inputs.title.get("title", ""), "subtitle": block.subtitle or inputs.title.get("subtitle", ""),
            "kicker": block.kicker or inputs.title.get("kicker", "")}
    return said if any(said.values()) else None
