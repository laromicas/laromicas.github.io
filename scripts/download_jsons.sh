#!/bin/bash
google_key=$1

SCRIPT_DIR=$( cd -- "$( dirname -- "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )

SYSTEMS_URL="https://sheets.googleapis.com/v4/spreadsheets/1LgU7uJOtVOUWYkdoaeSbux41biFwpbzVosm98bgdN3k/values/Systems!A1:E3000?key=${google_key}"
MIA_URL="https://sheets.googleapis.com/v4/spreadsheets/1LgU7uJOtVOUWYkdoaeSbux41biFwpbzVosm98bgdN3k/values/MIA!A1:F3000?key=${google_key}"
GC_ISO_RVZ_URL="https://sheets.googleapis.com/v4/spreadsheets/1LgU7uJOtVOUWYkdoaeSbux41biFwpbzVosm98bgdN3k/values/gc-iso-rvz!A1:G4000?key=${google_key}"
WII_ISO_RVZ_URL="https://sheets.googleapis.com/v4/spreadsheets/1LgU7uJOtVOUWYkdoaeSbux41biFwpbzVosm98bgdN3k/values/wii-iso-rvz!A1:G4000?key=${google_key}"

cd $SCRIPT_DIR
cd ..
mkdir -p data

# Download a tab and replace the published file only when the answer is good.
# update <name> <url> <file> [fix]
update() {
    echo "Downloading $1 JSON file from Google Sheets..."
    local answer
    answer=$(mktemp)
    curl -s "$2" > "${answer}"
    if python ./scripts/check_sheet.py "${answer}" "$3"; then
        cat "${answer}" > "$3"
        if [ "$4" = "fix" ]; then python ./scripts/fix_json.py "$3"; fi
    fi
    rm -f "${answer}"
}

update "Systems" "${SYSTEMS_URL}" data/systems.json
update "MIA" "${MIA_URL}" data/mia.json
update "GC ISO RVZ" "${GC_ISO_RVZ_URL}" data/gc-iso-rvz.json fix
update "Wii ISO RVZ" "${WII_ISO_RVZ_URL}" data/wii-iso-rvz.json fix

# datoso 2.x: the SystemsV2 tab. A bad sheet keeps the last good v2 file and does not stop the v1 files above.
SYSTEMS_V2_URL="${SYSTEMS_URL/Systems!A1:E3000/SystemsV2!A1:Z3000}"
echo "Building the datoso 2.x systems JSON file..."
raw_v2=$(mktemp)
curl -s "${SYSTEMS_V2_URL}" > "${raw_v2}"
python ./scripts/build_systems_v2.py "${raw_v2}" data/v2/systems.json || echo "systems v2 was not updated"
rm -f "${raw_v2}"

exit 0
