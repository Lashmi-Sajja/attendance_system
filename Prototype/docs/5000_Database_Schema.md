# Prototype Database Schema

This document provides a simplified definition of the PostgreSQL database schema for the prototype. The structure is streamlined to support the core functionality for the fixed user base of 47 students and 2 faculty members.

## 1. Schema Design Philosophy

The schema is centered around a `users` table for identity. `students` and `faculty` tables hold role-specific details. The structure is flat and simple, removing the complexity of a multi-departmental college structure.

**Note on `pgvector`**: This schema requires the `pgvector` extension to be enabled in the PostgreSQL database to support the `vector` data type for storing facial embeddings.

## 2. Custom Enum Types

```sql
-- Defines the possible roles a user can have
CREATE TYPE user_role AS ENUM ('student', 'faculty');

-- Defines the possible states for an attendance record
CREATE TYPE attendance_status AS ENUM ('present', 'absent');

-- Defines the days of the week for the timetable
CREATE TYPE day_of_week AS ENUM ('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday');
```

## 3. Table Definitions

### `users` (Central Identity Table)
Stores core identity details. The `id` from this table is the foreign key for the `students` and `faculty` tables.

| Column                | Data Type      | Constraints                               | Description                               |
|:----------------------|:---------------|:------------------------------------------|:------------------------------------------|
| `id`                  | `uuid`         | **Primary Key**, `default: uuid_generate_v4()`| Unique identifier for the user.           |
| `full_name`           | `text`         | `NOT NULL`                                | User's full name.                         |
| `role`                | `user_role`    | `NOT NULL`                                | Role of the user ('student' or 'faculty').|
| `face_embedding`      | `vector(128)`  | `NOT NULL`                                | 128-dimension vector representing the user's face. Requires `pgvector`.|
| `created_at`          | `timestamptz`  | `default: now()`                         | Timestamp of user creation.               |

### `faculty` (Profile Table)
Stores profile information for faculty members.

| Column | Data Type | Constraints | Description |
|:---|:---|:---|:---|
| `user_id` | `uuid` | **Primary Key**, **Foreign Key -> users(id)** | Links to the central `users` table. |


### `students` (Profile Table)
Stores profile information for students. For the prototype, all students are considered part of a single group.

| Column | Data Type | Constraints | Description |
|:---|:---|:---|:---|
| `user_id` | `uuid` | **Primary Key**, **Foreign Key -> users(id)** | Links to the central `users` table. |


### `classes`
Defines a specific course/subject.

| Column | Data Type | Constraints | Description |
|:---|:---|:---|:---|
| `id` | `uuid` | **Primary Key** | Unique identifier for the class. |
| `class_name` | `text` | `NOT NULL` | Name of the subject (e.g., "Software Engineering"). |
| `class_code` | `text` | `NOT NULL`, `UNIQUE` | Unique code for the class (e.g., "CS-301"). |

### `timetable`
Schedules a class for a specific faculty at a given time. All students are assumed to be in the same section.

| Column | Data Type | Constraints | Description |
|:---|:---|:---|:---|
| `id` | `uuid` | **Primary Key** | Unique identifier for the timetable entry. |
| `class_id` | `uuid` | `NOT NULL`, **Foreign Key -> classes(id)** | The class being taught. |
| `faculty_id` | `uuid` | `NOT NULL`, **Foreign Key -> faculty(user_id)** | The faculty member teaching the class. |
| `day_of_week`| `day_of_week`| `NOT NULL` | Day of the week for the class. |
| `period` | `smallint` | `NOT NULL` | The class hour (e.g., 1, 2, 3). |

### `attendance_records`
The transaction log for all attendance events.

| Column | Data Type | Constraints | Description |
|:---|:---|:---|:---|
| `id` | `bigserial` | **Primary Key** | Unique identifier for the record. |
| `student_id` | `uuid` | `NOT NULL`, **Foreign Key -> students(user_id)** | The student who this record belongs to. |
| `timetable_id` | `uuid` | `NOT NULL`, **Foreign Key -> timetable(id)** | The specific class session for this record. |
| `attendance_date`| `date` | `NOT NULL` | The date of the attendance. |
| `status` | `attendance_status`| `NOT NULL`, `default: 'present'` | Status of the attendance. |
| `created_at` | `timestamptz` | `default: now()` | Timestamp of when the record was created. |

*Note: A composite unique key `(student_id, timetable_id, attendance_date)` is critical to prevent duplicate entries.*