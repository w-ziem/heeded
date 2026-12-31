from heeded.setup_file import Inventory
from heeded.finding import Finding

import io

def lint(inventory : Inventory) -> list[Finding] :
    """Checks inventory files for inactive paths"""
    pass    


def paths_in(text: str) -> list[(int, str)] :
    """(line number, path) for every path in backticks only. TODO: imports @ and links"""
    line_counter = 1
    inside_code_block = False
    paths_found = list()
    for line in io.StringIO(text) :
        # detect code blocks
        if "```" in line :
            inside_code_block = not inside_code_block
            line_counter += 1
            continue

        # backticks
        if '`' in line and not inside_code_block :
            start = line.find('`') + 1
            path = line[start:line.find('`', start)]
            paths_found.append((line_counter, path))

        # @ imports
        if '@' in line and not inside_code_block :
            start = line.find('@') + 1
            path = line[start:].split()[0]
            paths_found.append((line_counter, path))
        

        line_counter += 1
    return paths_found

def check_paths() -> list[Finding]:
    raise NotImplementedError()
def check_paths() -> list[Finding]:
    raise NotImplementedError()
def check_paths() -> list[Finding]:
    raise NotImplementedError()
