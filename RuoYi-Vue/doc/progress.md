# Yinput Java Project - Progress Log

## 2026-03-22 Fix SQL error 1136

### Problem

Running the `guqin.sql` initialization script failed while inserting `sys_menu` rows:

```
1136 : Column count doesn't match value count at row 1
```

### Root cause

The `sys_menu` table in the RuoYi-Vue framework has **20 columns**, but the menu INSERT statements in `guqin.sql` provided only **18 values**, missing two newer columns:

- **`query`** (7th column) - route query parameters
- **`route_name`** (8th column) - route name

### Fix

In all 28 `sys_menu` INSERT statements, two empty string values `''`, `''` were added between `component` and `is_frame`, so the value count goes from 18 to 20 and matches the table structure.

### Files touched

- `RuoYi-Vue/sql/guqin.sql` - lines 247-280 (the menu SQL section)

### Current status

- [x] SQL error fixed
- [ ] Re-run the SQL script to verify

### Next step

Re-run the fixed `guqin.sql` script in your database tool to verify that all rows insert correctly.
> **Note**: if the script has already been run and some data was inserted successfully (for example the `guqin_tuning_string` table), clean up that data first or run only the menu SQL section.

---

## 2026-03-22 Hide RuoYi's default admin menus

### Requirement

Remove the four default modules **System Management**, **System Monitoring**, **System Tools**, and **RuoYi Website** from the sidebar, keeping only the business menu (Guqin Management).

### Approach

Hide the menus (`visible = '1'`) instead of deleting them. This way:

- The four menus no longer appear in the sidebar
- Underlying system features (user management, role management, etc.) remain reachable via direct URL
- Normal system operation is unaffected

### Files changed

1. **`sql/ry_20250522.sql`** (lines 162-165)
   - For the four INSERT statements with menu_id 1, 2, 3, 4, change `visible` from `'0'` to `'1'`

2. **`sql/guqin.sql`** (appended at the end)
   - Added `UPDATE sys_menu SET visible = '1' WHERE menu_id IN (1, 2, 3, 4);` (applies to already initialized databases)
   - Added `UPDATE sys_menu SET order_num = 1 WHERE menu_id = 2000;` (moves Guqin Management to the first position)

### Current status

- [x] SQL scripts updated
- [ ] Run the UPDATE statements in the database to verify the effect

### Next step

- **Fresh deployment**: run `ry_20250522.sql` + `guqin.sql` directly
- **Already initialized database**: just run these two statements:
  ```sql
  UPDATE sys_menu SET visible = '1' WHERE menu_id IN (1, 2, 3, 4);
  UPDATE sys_menu SET order_num = 1 WHERE menu_id = 2000;
  ```
