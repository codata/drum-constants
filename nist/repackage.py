#!/usr/bin/env python3
"""
This script repackages files published by NIST about the fundamental physical constants.

For each published version, it produces:
- A JSON file with the constants values and attributes
- A clean CSV version of the NIST ascii data file

A JSON and CSV file is also produced with the known NIST identifiers and names.
This is necessary to crosswalk as the NIST unique constant identifiers are not published in the ASCII files.

Author:
- Pascal Heus (https://github.com/kulnor)

This work is licensed under the terms of the MIT license.
For a copy, see <https://opensource.org/licenses/MIT>.

"""

import argparse
import csv
import json
import logging
import os
import re
from dataclasses import asdict, dataclass, field
from functools import cache

ALL_VERSIONS = [1998,2002,2006,2010,2014,2018,2022]
script_dir = os.path.dirname(os.path.abspath(__file__))


@dataclass(frozen=True)
class NistAsciiErratum:
    """Confirmed upstream typo in a verbatim NIST allascii_<year>.txt file."""

    expected_raw_value: str
    patched_value: str
    issue: str
    reason: str


# Archived NIST ASCII files (nist/<year>/allascii_<year>.txt) are preserved verbatim for
# provenance. Confirmed upstream typographical errors are patched deterministically here
# during repackaging, guarded by exact-match checks on the raw ASCII string so an eventual
# upstream correction is never overwritten.
NIST_ASCII_ERRATA: dict[tuple[int, str], NistAsciiErratum] = {
    (1998, "magnetic constant"): NistAsciiErratum(
        expected_raw_value="1 256 637.061 435 917...",
        patched_value="12.566 370 614... e-7",
        issue="https://github.com/codata/drum-constants/issues/23",
        reason=(
            "nist/1998/allascii_1998.txt (line 181) omits the exponent, making the printed "
            "value 10^12 times too large relative to mu_0 = 4*pi*10^-7 N A^-2. Confirmed against "
            "nist/1998/all_1998.pdf and Mohr & Taylor (2000), Rev. Mod. Phys. 72, Table XXIV, p. 448."
        ),
    ),
}


@dataclass(frozen=True)
class NistAsciiOmission:
    """Published NIST constant omitted from a verbatim allascii_<year>.txt file."""

    quantity: str
    nist_value: str
    nist_uncertainty: str | None
    unit: str
    issue: str
    source: str


# Pre-2010 NIST allascii_<year>.txt exports omitted elementary charge (e) and atomic unit of
# charge (Ae), even though both were published in the accompanying PDF tables. They are
# supplemented here deterministically during repackaging, guarded against duplicate insertion
# if an upstream ASCII file already contains the quantity.
NIST_ASCII_OMISSIONS: dict[int, tuple[NistAsciiOmission, ...]] = {
    1998: (
        NistAsciiOmission(
            quantity="atomic unit of charge",
            nist_value="1.602 176 462(63) e-19",
            nist_uncertainty=None,
            unit="C",
            issue="https://github.com/codata/drum-constants/issues/24",
            source="nist/1998/all_1998.pdf (p. 1) & nist/1998/nonsi_1998.pdf (p. 1)",
        ),
        NistAsciiOmission(
            quantity="elementary charge",
            nist_value="1.602 176 462(63) e-19",
            nist_uncertainty=None,
            unit="C",
            issue="https://github.com/codata/drum-constants/issues/24",
            source="nist/1998/all_1998.pdf (p. 1) & nist/1998/nonsi_1998.pdf (p. 1)",
        ),
    ),
    2002: (
        NistAsciiOmission(
            quantity="atomic unit of charge",
            nist_value="1.602 176 53(14) e-19",
            nist_uncertainty=None,
            unit="C",
            issue="https://github.com/codata/drum-constants/issues/24",
            source="nist/2002/all_2002.pdf (p. 1) & nist/2002/nonsi_2002.pdf (p. 1)",
        ),
        NistAsciiOmission(
            quantity="elementary charge",
            nist_value="1.602 176 53(14) e-19",
            nist_uncertainty=None,
            unit="C",
            issue="https://github.com/codata/drum-constants/issues/24",
            source="nist/2002/all_2002.pdf (p. 1) & nist/2002/nonsi_2002.pdf (p. 1)",
        ),
    ),
    2006: (
        NistAsciiOmission(
            quantity="atomic unit of charge",
            nist_value="1.602 176 487(40) e-19",
            nist_uncertainty=None,
            unit="C",
            issue="https://github.com/codata/drum-constants/issues/24",
            source="nist/2006/all_2006.pdf (p. 1) & nist/2006/nonsi_2006.pdf (p. 1)",
        ),
        NistAsciiOmission(
            quantity="elementary charge",
            nist_value="1.602 176 487(40) e-19",
            nist_uncertainty=None,
            unit="C",
            issue="https://github.com/codata/drum-constants/issues/24",
            source="nist/2006/all_2006.pdf (p. 1) & nist/2006/nonsi_2006.pdf (p. 1)",
        ),
    ),
}

@dataclass
class PhysicalConstant:
    """
    Class to hold information for a physical constant and computed derived attributes
    """
    year: int
    # From NIST ASCII Files
    quantity: str
    nist_value: str
    nist_uncertainty: str | None
    unit: str | None
    # Derived
    nist_id: str | None = field(init=False, default=None)
    exponent: str | None = field(init=False, default=None)
    is_exact: bool = field(init=False, default=False)
    is_truncated: bool = field(init=False, default=False)
    str_value: str | None = field(init=False, default=None)
    str_uncertainty: str | None = field(init=False, default=None)
    numeric_value: float | None = field(init=False, default=None)
    numeric_uncertainty: float | None = field(init=False, default=None)

    def __post_init__(self):
        # truncated flag
        if '...' in self.nist_value:
            self.is_truncated = True
            # clean the string value
            self.nist_value = self.nist_value.replace('...', '')
        # uncertainty flag
        if self.year >= 2010:
            if self.nist_uncertainty and '(exact)' in self.nist_uncertainty:
                self.is_exact = True
        else:
            self.is_exact = not bool(re.search(r'\(\d+\)', self.nist_value))
        # exponent
        m = re.search(r'e([-\d]+)$', self.nist_value)
        if m:
            self.exponent = m.group()

        if self.year < 2010 and not self.is_exact:
            # Prior to 2010, the uncertainty was blended in the value. For examples:
            # - 1.000 014 98(90) e-10
            # - 6.644 656 20(33) e-27
            # - 931.494 028(23)
            # - 376.730 313 461...
            # - 8.617 343(15) e-5
            # - 2.187 691 2541(15) e6
            #
            # Extract uncertainty from the value
            match = re.search(r'([0-9. ]+)\((\d+)\)\s*(e[-+]?\d+)?', self.nist_value)
            if match:
                # Remove spaces from the main number and count the number of digits after the decimal point
                main_number = match.group(1).replace(' ', '')
                uncertainty_digits = len(main_number.split('.')[1]) if '.' in main_number else 0
                uncertainty_value = match.group(2)

                # Create the uncertainty string with the correct number of zeros
                uncertainty = '0.' + '0' * (uncertainty_digits - len(uncertainty_value)) + uncertainty_value

                # Format the NIST way (with space separators every 3 decimal digits)
                parts = uncertainty.split('.')
                integer_part, decimal_part = parts
                decimal_part = ' '.join([decimal_part[i:i+3] for i in range(0, len(decimal_part), 3)])
                decimal_part = re.sub(r' (\d)$', r'\1', decimal_part) # if there is only one digit at the end, merge it with previous group. For example .000 000 007 9 --> .000 000 0079

                # Append the exponent if present
                exponent = match.group(3)

                # set uncertaintly string value
                self.nist_uncertainty = f"{integer_part}.{decimal_part}"
                if exponent:
                    self.nist_uncertainty += ' '+exponent

            # remove the uncertainty from the string value
            self.nist_value = re.sub(r'\(\d+\)', '', self.nist_value)
        else:
            pass
        # initializes computed properties
        self.str_value = self.nist_value.replace(' ', '').replace('...', '')
        self.numeric_value = float(self.str_value)
        if not self.is_exact and self.nist_uncertainty is not None:
            self.str_uncertainty = self.nist_uncertainty.replace(' ', '')
            self.numeric_uncertainty = float(self.str_uncertainty)


class PhysicalConstantEncoder(json.JSONEncoder):
    """
    Custom JSON encoder to handle the PhysicalConstant class
    """
    def default(self, o):
        if isinstance(o, PhysicalConstant):
            result = asdict(o)
            return result
        return super().default(o)

@cache
def get_corrcoeff(year):
    """
    Returns the correlation coefficient ASCII file for the given year if it exists.
    """
    corrceoff_filepath = os.path.join(script_dir, str(year), f'corrcoef{year}.txt')
    if os.path.isfile(corrceoff_filepath):
        with open(corrceoff_filepath, 'r') as f:
            lines = f.readlines()
            return lines
    else:
        return None

@cache
def get_corrcoeff_id_name(year):
    """
    Extract a dictionary of id/name pairs from the correlation coefficient ASCII file.

    Lines documenting the names and ids have contain '---'

    """
    data = {}
    lines = get_corrcoeff(year)
    if lines:
        for line in lines:
            if "---" in line:
                # parse this line and extract name / id
                pattern = r'(\S+)\s*---\s*(.+)'
                m = re.search(pattern, line)
                if m:
                    id = m.group(1)
                    name = m.group(2).strip()
                    # add to dictionary
                    data[id] = name
    return data


@cache
def get_corrcoeff_name_id(year):
    """
    Extract a dictionary of name/id pairs from the correlation coefficient ASCII file.

    This simply inverst the id/name dictionary.
    """
    data = get_corrcoeff_id_name(year)
    if data:
        data = {value: key for key, value in data.items()}
        return data


@cache
def get_nist_ids():
    """
    Loads and returns the NIST identifiers from the generated JSON file.
    """
    filepath = os.path.join(script_dir, 'nist_ids.json')
    with open(filepath, 'r') as f:
        return json.load(f)

@cache
def get_nist_names():
    """
    Loads and returns the NIST names and their identifier.
    """
    data = {}
    nist_ids = get_nist_ids()
    for id,names in nist_ids.items():
        for name in names:
            data[name] = id
    return data


def ids_to_json():
    """
    Produces a json file with the known NIST identifiers and names.

    This collects ids from the correlation coefficient ASCII files across all available versions.
    Some names are not in the ASCII files and manually added to the dictionary.
    The first entry in the array is considered the preferred one.

    """
    data = {}
    # Know values / entries not in corrcoeff files
    data['Ae'] = ["atomic unit of charge"]
    data['charge90'] = ["conventional value of coulomb-90"]
    data["e"] = ["elementary charge"]
    data['ral'] = ["alpha particle rms charge radius"]
    data['mtauc2mev'] = ["tau mass energy equivalent in MeV"] # also known as tau energy equivalent (but this seems less acccurate)
    # load identifier data from corrcoeff files
    for year in reversed(ALL_VERSIONS): # reverse order to get most recent entry first (preferred)
        year_data = get_corrcoeff_id_name(year)
        if year_data:
            for id, name in year_data.items():
                if id in data:
                    # add additional name if needed
                    if name not in data[id]:
                        data[id].append(name)
                else:
                    # create new entry
                    data[id] = [name]
    # Disambiguate NIST IDs where corrcoef files reuse or rename an identifier
    if 'uj' in data:
        data['uj'] = [n for n in data['uj'] if n != 'atomic mass unit-joule relationship']
    data['Ruj'] = ['atomic mass unit-joule relationship']
    if 'ukg' in data:
        data['ukg'] = [n for n in data['ukg'] if n != 'atomic mass unit-kilogram relationship']
    data['Rukg'] = ['atomic mass unit-kilogram relationship']
    # alternate names
    data['d220sil'].append("{220} lattice spacing of silicon") # known as 'lattice spacing of Si (220)'
    # cleanup
    data.pop('Constants', None) # rogue entry from one of the corrcoeff files
    # sort by key
    data = dict(sorted(data.items()))
    # write to json file
    with open(os.path.join(script_dir, 'nist_ids.json'), 'w') as f:
        json.dump(data, f, indent=4)
    get_nist_ids.cache_clear()
    get_nist_names.cache_clear()
    lookup_id.cache_clear()

def ids_to_csv():
    """
    Produces a csv file with the known NIST identifiers and names.
    """
    # write to csv file
    data = get_nist_ids()
    with open(os.path.join(script_dir, 'nist_ids.csv'), 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['id', 'name'])
        for id, names in data.items():
            for name in names:
                writer.writerow([id, name])

@cache
def lookup_id(name):
    """
    Lookup the NIST identifier for the given name.

    Note that some abbreviations are expanded before lookup.

    """
    # expand known abbreviations
    if 'mag.' in name:
        name = name.replace('mag.', 'magnetic')
    if 'mom.um' in name:
        name = name.replace('mom.um', 'momentum')
    if 'mom.' in name:
        name = name.replace('mom.', 'moment')
    if 'gyromag.' in name:
        name = name.replace('gyromag.', 'gyromagnetic')
    # lookup
    id = get_nist_names().get(name)
    return id

def read_allascii_file(filename: str, year: int) -> list[PhysicalConstant]:
    constants = []
    with open(filename, 'r') as file:
        # Skip initial lines until we reach the ----------
        for line in file:
            if line.strip().startswith("----------"):
                break

        # Process the rest of the file
        for line in file:
            if year >= 2010:
                quantity = line[0:60].strip()
                raw_value = line[60:85].strip()
                nist_uncertainty = line[85:110].strip()
                unit = line[110:].strip()
            else:
                # prior to 2010, the uncertainly is blended in the value
                # and the column positions are different
                quantity = line[0:62].strip()
                raw_value = line[62:96].strip()
                nist_uncertainty = None
                unit = line[96:].strip()

            erratum = NIST_ASCII_ERRATA.get((year, quantity))
            if erratum is not None:
                if raw_value == erratum.expected_raw_value:
                    logging.warning(
                        f"Applying NIST ASCII erratum for {year} {quantity!r}: "
                        f"{raw_value!r} -> {erratum.patched_value!r} ({erratum.issue})"
                    )
                    raw_value = erratum.patched_value
                else:
                    logging.info(
                        f"Skipping NIST ASCII erratum for {year} {quantity!r}: "
                        f"raw value {raw_value!r} differs from expected {erratum.expected_raw_value!r}"
                    )

            constants.append(
                PhysicalConstant(
                    year=year,
                    quantity=quantity,
                    nist_value=raw_value,
                    nist_uncertainty=nist_uncertainty,
                    unit=unit,
                )
            )

    present_quantities = {c.quantity for c in constants}
    for omission in NIST_ASCII_OMISSIONS.get(year, ()):
        if omission.quantity in present_quantities:
            logging.info(
                f"Skipping NIST ASCII omission patch for {year} {omission.quantity!r}: already present in file"
            )
            continue
        logging.warning(
            f"Supplementing NIST ASCII omission for {year} {omission.quantity!r}: "
            f"{omission.nist_value!r} from {omission.source} ({omission.issue})"
        )
        patched = PhysicalConstant(
            year=year,
            quantity=omission.quantity,
            nist_value=omission.nist_value,
            nist_uncertainty=omission.nist_uncertainty,
            unit=omission.unit,
        )
        insert_idx = next(
            (i for i, existing in enumerate(constants) if existing.quantity.lower() > omission.quantity.lower()),
            len(constants),
        )
        constants.insert(insert_idx, patched)
        present_quantities.add(omission.quantity)

    return constants

def allascii_to_csv(constants: list[PhysicalConstant], filename: str):
    """
    Saves list of constants to csv file
    """
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Quantity', 'Value', 'Uncertainty', 'Unit'])
        for constant in constants:
            writer.writerow([constant.quantity, constant.nist_value, constant.nist_uncertainty, constant.unit])

def allascii_to_json(constants: list[PhysicalConstant], filename: str):
    """
    Saves list of constants to json file
    """
    with open(filename, 'w') as f:
        json.dump(constants, f, cls=PhysicalConstantEncoder, indent=2)

def main(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(description='Process physical constants from a text file and save to JSON.')
    parser.add_argument('year', nargs='*', type=int, help='The year(s) to process')
    parser.add_argument('-ll','--loglevel', help="Python logging level", default="INFO")

    args = parser.parse_args(argv)

    logging.basicConfig(format='%(asctime)s %(levelname)s %(message)s')
    if args.loglevel:
        logging.getLogger().setLevel(args.loglevel.upper())

    # Generate master NIST id lookup file
    ids_to_json()
    ids_to_csv()

    # Process allascii files
    if not args.year:
        # for all years if none specified
        years = ALL_VERSIONS
    else:
        # for specific years
        years = args.year
    for year in years:
        input_filename = f'allascii_{year}.txt'
        input_file = os.path.join(script_dir, str(year), input_filename)
        logging.info("="*80)
        logging.info(f"Processing {input_file}")

        constants = read_allascii_file(input_file, year)

        # lookup and add NIST identifier to constants
        for constant in constants:
            constant.nist_id = lookup_id(constant.quantity)
            if not constant.nist_id:
                logging.warning(f"NIST identifier not found for '{constant.quantity}'")

        # Save to JSON
        json_output_filename = f'{os.path.splitext(input_filename)[0]}.json'
        json_output_file = os.path.join(script_dir, str(year), json_output_filename)
        allascii_to_json(constants, json_output_file)
        logging.info(f"JSON Data has been saved to {json_output_file}")

        # Save to CSV
        csv_output_filename = f'{os.path.splitext(input_filename)[0]}.csv'
        csv_output_file = os.path.join(script_dir, str(year), csv_output_filename)
        allascii_to_csv(constants, csv_output_file)
        logging.info(f"CSV Data has been saved to {csv_output_file}")

if __name__ == "__main__":
    main()
