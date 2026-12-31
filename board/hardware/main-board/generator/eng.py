"""The engine odw sch generate hands to board.build(proj, api) (plugin API 1), for the block modules.

board.build() binds it before it imports any block module; the block modules then take the engine's helpers
through sch.py, draw.py, library.py and overview.py, which read them from `api` here. Outside a run there is
no engine: the block modules are not imported on their own.
"""

api = None


def bind(a):
    global api
    api = a
