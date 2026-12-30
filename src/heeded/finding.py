from dataclasses import dataclass


@dataclass
class Finding :
    subject : str
    evidence : str
    action : str
