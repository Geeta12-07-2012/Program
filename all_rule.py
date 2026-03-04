import pandas as pd
import re

# -----------------------------
# Load files
# -----------------------------
source_df = pd.read_csv("latam_fi_raw.csv")
map_df = pd.read_csv("latam_02_ac_fl_am.csv")

# Optional but recommended
source_df = source_df.fillna('')
map_df = map_df.fillna('')



# ==========================================================
# RULE CHECK FUNCTION
# ==========================================================

# def check_value(value, rule_str):

#     # ------------------------------------------------------
#     # 1️⃣ If mapping rule is NaN → no restriction
#     # ------------------------------------------------------
#     if pd.isna(rule_str):
#         return True

#     rule_str = str(rule_str).strip()

#     # ------------------------------------------------------
#     # 2️⃣ Wildcard rules → match everything
#     # ------------------------------------------------------
#     if rule_str in ('*', '', '.'):
#         return True

#     # ------------------------------------------------------
#     # 3️⃣ Detect if source value is empty
#     # ------------------------------------------------------
#     is_value_empty = (
#         pd.isna(value) or str(value).strip() == ''
#     )

#     # ------------------------------------------------------
#     # 4️⃣ If rule is "empty"
#     # ------------------------------------------------------
#     if rule_str.lower() == 'empty':
#         return is_value_empty

#     # ------------------------------------------------------
#     # 5️⃣ Exclusion rule
#     # ------------------------------------------------------
#     if rule_str.startswith('<>'):

#         # Exclusion set
#         if rule_str.startswith('<>{') and rule_str.endswith('}'):
#             items = rule_str[3:-1].split(';')
#             return not any(check_value(value, item.strip()) for item in items)

#         # Single exclusion
#         return str(value) != rule_str[2:]

#     # ------------------------------------------------------
#     # 6️⃣ Inclusion set {A;B;C}
#     # ------------------------------------------------------
#     if rule_str.startswith('{') and rule_str.endswith('}'):
#         items = rule_str[1:-1].split(';')
#         return any(check_value(value, item.strip()) for item in items)

#     # ------------------------------------------------------
#     # 7️⃣ If source empty but rule specific → no match
#     # ------------------------------------------------------
#     if is_value_empty:
#         return False

#     value = str(value)

#     # ------------------------------------------------------
#     # 8️⃣ Range rule (example: 1000[01..99])
#     # ------------------------------------------------------
#     if '[' in rule_str and '..' in rule_str:
#         match = re.match(r'(\w+)\[(\w+)\.\.(\w+)\]', rule_str)
#         if match:
#             prefix, start, end = match.groups()
#             total_len = len(prefix) + len(start)
#             padded_val = value.zfill(total_len)

#             return (
#                 padded_val.startswith(prefix)
#                 and (prefix + start) <= padded_val <= (prefix + end)
#             )

#     # ------------------------------------------------------
#     # 9️⃣ Wildcard prefix (example: 1000*)
#     # ------------------------------------------------------
#     if rule_str.endswith('*'):
#         prefix = rule_str[:-1]
#         return value.startswith(prefix)

#     # ------------------------------------------------------
#     # 🔟 Zero-padded numeric match
#     # ------------------------------------------------------
#     if rule_str.isdigit():
#         return value.zfill(len(rule_str)) == rule_str

#     # ------------------------------------------------------
#     # 1️⃣1️⃣ Direct match
#     # ------------------------------------------------------
#     return value == rule_str


# # ==========================================================
# # DEFINE COLUMNS TO CHECK (ADD AS MANY AS YOU WANT)
# # ==========================================================

# columns_to_check = ["saknr", "rmvct", "bukrs"]  # Add more if needed

# # ==========================================================
# # OPTIONAL: Sort mapping by priority (if column exists)
# # ==========================================================

# if "priority" in map_df.columns:
#     map_df = map_df.sort_values("priority")

# # ==========================================================
# # PREPARE OUTPUT COLUMNS
# # ==========================================================

# source_df["mapped_account"] = None
# source_df["mapped_flow"] = None

# # ==========================================================
# # APPLY RULE ENGINE
# # ==========================================================

# for src_index, src_row in source_df.iterrows():

#     for _, map_row in map_df.iterrows():

#         all_match = True

#         # Check all required columns (AND condition)
#         for col in columns_to_check:

#             src_val = src_row.get(col)
#             map_val = map_row.get(col)

#             if not check_value(src_val, map_val):
#                 all_match = False
#                 break   # Stop checking remaining columns

#         # If all columns matched
#         if all_match:

#             # Assign output fields (change as per your mapping file)
#             if "account" in map_df.columns:
#                 source_df.at[src_index, "mapped_account"] = map_row["account"]

#             if "flow" in map_df.columns:
#                 source_df.at[src_index, "mapped_flow"] = map_row["flow"]

#             break   # Stop checking further mapping rows


# # ==========================================================
# # SAVE RESULT
# # ==========================================================
# source_df[source_df["saknr","rmvct","account","flow"]]
# # source_df.to_csv("output.csv", index=False)

# print("Mapping completed successfully.")

columns_to_check = ["saknr", "rmvct", "kumsl"]

# Optional: sort by priority
if "priority" in map_df.columns:
    map_df = map_df.sort_values("priority")

# Add source row id
source_df["source_id"] = source_df.index

results = []

# --------------------------------------------
# Vectorized rule matching function
# --------------------------------------------

def match_series(series, rule):

    if pd.isna(rule):
        return pd.Series(True, index=series.index)

    rule = str(rule).strip()

    if rule in ('*', '', '.'):
        return pd.Series(True, index=series.index)

    is_empty = series.isna() | (series.astype(str).str.strip() == "")

    if rule.lower() == "empty":
        return is_empty

    if rule.startswith("{") and rule.endswith("}"):
        items = [x.strip() for x in rule[1:-1].split(";")]
        mask = pd.Series(False, index=series.index)
        for item in items:
            mask |= match_series(series, item)
        return mask

    if rule.endswith("*"):
        return series.astype(str).str.startswith(rule[:-1], na=False)

    return series.astype(str) == rule


# --------------------------------------------
# Apply ALL rules (no skipping)
# --------------------------------------------

for rule_id, map_row in map_df.iterrows():

    mask = pd.Series(True, index=source_df.index)

    for col in columns_to_check:
        mask &= match_series(source_df[col], map_row[col])

    matched_rows = source_df[mask]

    if not matched_rows.empty:
        temp = matched_rows[["source_id"]].copy()
        temp["rule_id"] = rule_id
        temp["account"] = map_row.get("account")
        temp["flow"] = map_row.get("flow")
        temp["priority"] = map_row.get("pririty")


        results.append(temp)

# --------------------------------------------
# Final matched table
# --------------------------------------------

if results:
    match_df = pd.concat(results, ignore_index=True)
else:
    match_df = pd.DataFrame()

print(match_df.head())
print("All matches saved.")
