from heeded.setup_file import Inventory
from heeded.finding import Finding

import io

def lint(inventory : Inventory) -> list[Finding] :
    """Checks inventory files for inactive paths"""
    pass    


def paths_in(text: str) -> list[(int, str)] :
    """(line number, path) for every path in backticks only. TODO: imports @ and links"""
    line_counter = 1
    paths_found = list()
    for line in io.StringIO(text) :
        #backticks
        if '`' in line :
            start = line.find('`') + 1
            path = line[start:line.find('`', start)]
            paths_found.append((line_counter, path))
            print(paths_found)
        line_counter += 1
    return paths_found
