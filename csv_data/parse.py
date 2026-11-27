from __future__ import annotations

import argparse
import csv
from pathlib import Path
import re
import time


DUPLICATED_MEMBERS = {'384470221': '400085235', '287490683': '359129150'}
COUNT_CORRECTION_2024 = {
    '142487402': 2,
    '230655343': 3,
    '10931908': 1,
    '144593412': 6,
    '63480222': 4 - 3,
    '181901472': 88 - 87,
    '209469293': 21 - 20,
    '191101454': 33 - 30,
    '173803532': 26 - 25,
    '144930372': 4 - 3,
    '182702377': 24 - 23,
    '186402245': 24 - 23,
    '186512406': 2 - 1,
    '13736322': 38 - 35,
    '123140522': 2 - 1,
    '65449942': 3 - 2,
    '166638942': 11 - 9,
    '188935919': 2 - 1,
    '162085012': 3 - 2,
    '192339990': 4 - 3,
    '130099082': 13 - 12,
    '75267082': 66 - 65,
    '345782305': 35 - 33,
    '187551728': 41 - 37,
    '186209417': 23 - 19,
    '242989952': 3 - 2,
    '191235708': 1 - 0,
    '364969331': 2 - 1,
    '161676482': 3 - 2,
    '187993851': 3 - 2,
    '247723079': 14 - 13,
    '14019136': 19 - 17,
    '193492885': 136 - 135,
    '183532518': 7 - 6,
    '162052452': 11 - 10,
    '163642162': 46 - 45,
    '135846902': 27 - 26,
    '213954069': 55 - 53,
    '215332377': 4 - 3,
    '40581222': 1 - 0,
    '124848112': 2 - 1,
    '175074102': 7 - 5,
    '13950922': 9 - 8,
    '161064132': 1 - 0,
    '370311192': 2 - 1,
    '7110044': 5 - 4,
    '220201521': 1 - 0,
    '170551742': 4 - 2,
    '25833082': 10 - 9,
    '262934349': 4 - 3,
    '211388044': 2 - 1,
    '103179442': 9 - 7,
    '186265343': 64 - 63,
    '182626833': 8 - 7,
    '103975462': 74 - 72,
    '379184878': 12 - 11,
    '11089737': 16 - 15,
    '185861635': 2 - 1,
    '184070164': 6 - 4,
    '130922512': 27 - 26,
    '180696022': 1 - 0,
    '137388842': 64 - 63,
    '53535452': 1,
    '184254027': 4,
}
COUNT_CORRECTION_2025 = {
    '199858933': 1,
}
HEADERS_CSV = ['Name', 'Member ID', 'Events attended']
HEADERS_XLS = ['Name', 'Member ID', 'Meetups attended']

CSV_DIR = Path(__file__).resolve().parent
ROOT_DIR = CSV_DIR.parent
HTML_FILE = ROOT_DIR / 'index.html'
CURRENT_YEAR = '2026'


def lut_members_from_file(base_path: Path):
  xls_path = Path(f'{base_path}.xls')
  if xls_path.exists():
    return lut_members_from_csv(xls_path, delimiter='\t', headers=HEADERS_XLS)
  csv_path = Path(f'{base_path}.csv')
  if csv_path.exists():
    return lut_members_from_csv(csv_path, delimiter=',', headers=HEADERS_CSV)
  if base_path.exists():
    return lut_members_from_csv(base_path, delimiter=',', headers=HEADERS_CSV)
  raise FileNotFoundError(base_path)


def lut_members_from_csv(csv_file: Path, delimiter: str, headers: list[str]):
  with open(csv_file, 'r', encoding='utf-8', newline='') as csvfile:
    csvreader = csv.reader(csvfile, delimiter=delimiter)

    # Get the column IDs we're interested in
    firstrow = next(csvreader)
    field_ids = [firstrow.index(field) for field in headers]

    # Create LUT (prefer canonical member ID's name when merging duplicates)
    currmembers = {}
    canonical_name_set = set()
    for row in csvreader:
      if not row:
        continue
      name = row[field_ids[0]]
      member_id = row[field_ids[1]]
      times = int(float(row[field_ids[2]]))
      is_duplicate = member_id in DUPLICATED_MEMBERS
      final_member_id = DUPLICATED_MEMBERS[member_id] if is_duplicate else member_id

      if final_member_id in currmembers:
        currmembers[final_member_id][1] += times
        if not is_duplicate and final_member_id not in canonical_name_set:
          currmembers[final_member_id][0] = name
          canonical_name_set.add(final_member_id)
      else:
        currmembers[final_member_id] = [name, times]
        if not is_duplicate:
          canonical_name_set.add(final_member_id)

  return currmembers


def print_to_file(filename: Path, members: dict, ids: list):
  with open(filename, 'w', encoding='utf-8', newline='') as csvfile:
    writer = csv.writer(csvfile, quoting=csv.QUOTE_NONNUMERIC, lineterminator='\n')
    writer.writerow(['Name', 'Meetups attended'])
    for count, member_id in ids:
      if count > 0:
        writer.writerow([members[member_id][0], int(count)])


def find_latest_download(downloads_dir: Path) -> Path | None:
  matches = sorted(
      downloads_dir.glob('zurich-happy-runners_*_group_members.csv'),
      key=lambda p: p.stat().st_mtime,
      reverse=True,
  )
  return matches[0] if matches else None


def update_html_date(html_file: Path, curr_date: str):
  html_str = html_file.read_text(encoding='utf-8')
  pattern = re.compile(r"loadAllTables\('(\d{4}-\d{2}-\d{2})'\)")
  match = pattern.search(html_str)
  if not match:
    raise ValueError(f"Could not find loadAllTables('YYYY-MM-DD') in {html_file}")
  old_date = match.group(1)
  updated_html = pattern.sub(f"loadAllTables('{curr_date}')", html_str, count=1)
  html_file.write_text(updated_html, encoding='utf-8')
  print(f'Updated {old_date} to {curr_date}')


def parse_args():
  parser = argparse.ArgumentParser(
      description='Generate Zürich Happy Runners Hall of Fame ranking CSVs from a Meetup export.'
  )
  parser.add_argument(
      'date',
      nargs='?',
      default=time.strftime('%Y-%m-%d'),
      help='Snapshot date in YYYY-MM-DD format (default: today).',
  )
  parser.add_argument(
      '--input',
      type=Path,
      help='Path to the Meetup member export CSV (default: newest match in --downloads-dir).',
  )
  parser.add_argument(
      '--downloads-dir',
      type=Path,
      default=Path.home() / 'Downloads',
      help='Directory to search for downloaded Meetup CSVs (default: ~/Downloads).',
  )
  parser.add_argument(
      '--no-move',
      action='store_true',
      help='Read the input CSV in place without moving it into csv_data/.',
  )
  parser.add_argument(
      '--rebuild-all',
      action='store_true',
      help='Also recompute frozen historical years (2017-2025).',
  )
  return parser.parse_args()


def main():
  args = parse_args()
  curr_date = args.date

  stored_file = CSV_DIR / f'Zurich-Happy-Runners_Member_List_on_{curr_date}.csv'
  source_csv = args.input or find_latest_download(args.downloads_dir)

  if source_csv is not None:
    if not source_csv.exists():
      raise FileNotFoundError(f'Input CSV not found: {source_csv}')
    if args.no_move:
      current_member_file = source_csv
      print(f'Reading input CSV in place: {source_csv}')
    else:
      source_csv.rename(stored_file)
      current_member_file = stored_file
      print(f'Moved {source_csv} -> {stored_file}')
  else:
    current_member_file = CSV_DIR / f'Zurich-Happy-Runners_Member_List_on_{curr_date}'

  # Update the date in index.html
  update_html_date(HTML_FILE, curr_date)

  # Get the global ranking
  currmembers = lut_members_from_file(current_member_file)
  to_sort = []
  for mem, (_, count) in currmembers.items():
    if mem in COUNT_CORRECTION_2024:
      count += COUNT_CORRECTION_2024[mem]
    if mem in COUNT_CORRECTION_2025:
      count += COUNT_CORRECTION_2025[mem]
    to_sort.append([count, mem])
  to_sort.sort(reverse=True)

  global_filename = CSV_DIR / f'Ranking-Global-{curr_date}.csv'
  print_to_file(global_filename, currmembers, to_sort)
  print(f'Total members: {len(currmembers)}.')

  # Get the yearly rankings
  years = {
      '2017': {'last-before': '12-31-16', 'last-updated': '12-30-17'},
      '2018': {'last-before': '12-30-17', 'last-updated': '2018-12-29'},
      '2019': {'last-before': '2018-12-29', 'last-updated': '2019-12-31'},
      '2020': {'last-before': '2019-12-31', 'last-updated': '2020-10-23'},
      '2021': {'last-before': '2020-10-23', 'last-updated': '2021-12-27'},
      '2022': {'last-before': '2021-12-27', 'last-updated': '2022-12-31'},
      '2023': {'last-before': '2022-12-31', 'last-updated': '2023-12-28'},
      '2024': {'last-before': '2023-12-28', 'last-updated': '2025-01-02'},
      '2025': {'last-before': '2025-01-02', 'last-updated': '2025-12-29'},
      CURRENT_YEAR: {'last-before': '2025-12-29', 'last-updated': curr_date},
  }

  target_years = sorted(years) if args.rebuild_all else [CURRENT_YEAR]

  for year in target_years:
    members_prev_year = lut_members_from_file(
        CSV_DIR / f"Zurich-Happy-Runners_Member_List_on_{years[year]['last-before']}"
    )
    if year == CURRENT_YEAR:
      members_this_year = currmembers
    else:
      members_this_year = lut_members_from_file(
          CSV_DIR / f"Zurich-Happy-Runners_Member_List_on_{years[year]['last-updated']}"
      )

    to_sort = []
    for mem, (name, times) in members_this_year.items():
      if mem in COUNT_CORRECTION_2024 and year == '2024':
        times += COUNT_CORRECTION_2024[mem]
      if mem in COUNT_CORRECTION_2025 and year == '2025':
        times += COUNT_CORRECTION_2025[mem]

      times_prev_year = members_prev_year[mem][1] if mem in members_prev_year else 0

      if times > times_prev_year:
        to_sort.append([times - times_prev_year, mem])
      elif times < times_prev_year:
        print(mem, name, times, times_prev_year)

    to_sort.sort(reverse=True)

    date = years[year]['last-updated']
    year_filename = CSV_DIR / f'Ranking-{year}-{date}.csv'
    print_to_file(year_filename, members_this_year, to_sort)
    print(f'{year} active members: {len(to_sort)}.')


if __name__ == '__main__':
  main()
