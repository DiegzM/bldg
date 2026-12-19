"""Each building's own generators: one file per building, named after its id with underscores
(pasadena-st-andrews -> pasadena_st_andrews.py). Use them for parts only that building has, drawn with the shape
tools in ../generators.py (lathe, sweep, prism, bezier, molding ...). Register each with
@generator("building", building="<building-id>") so no other building uses it by accident. When a second building
needs the same part, move it into generators.py and make it general.
"""
