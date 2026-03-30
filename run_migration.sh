#!/bin/bash
# Quick Database Migration Script
# Run this to migrate from old schema to new production schema

set -e  # Exit on error

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║        DATABASE SCHEMA MIGRATION TO PRODUCTION                ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# Change to backend directory
cd "$(dirname "$0")/Prototype/backend"

# Activate virtual environment
echo "📦 Activating virtual environment..."
source venv/bin/activate

# Check current migration status
echo ""
echo "📊 Current migration status:"
alembic current

# Backup reminder
echo ""
echo "⚠️  IMPORTANT: Backup your database before proceeding!"
echo ""
echo "To backup:"
echo "  pg_dump -h localhost -U your_user -d attendance_db > backup_$(date +%Y%m%d).sql"
echo ""
read -p "Have you backed up your database? (yes/no): " backup_confirm

if [ "$backup_confirm" != "yes" ]; then
    echo "❌ Migration cancelled. Please backup your database first."
    exit 1
fi

# Apply migration
echo ""
echo "🔄 Applying schema migration..."
alembic upgrade head

if [ $? -ne 0 ]; then
    echo "❌ Migration failed!"
    exit 1
fi

echo ""
echo "✅ Schema migration applied successfully!"

# Check if we should migrate data
echo ""
read -p "Migrate existing data from old schema? (yes/no): " migrate_data

if [ "$migrate_data" == "yes" ]; then
    echo ""
    echo "🔄 Migrating data..."
    python migrate_data_to_new_schema.py
fi

# Check if we should populate test data
echo ""
read -p "Populate synthetic test data (2000 students + 400 faculty)? (yes/no): " populate_test

if [ "$populate_test" == "yes" ]; then
    echo ""
    echo "🔄 Generating test data..."
    python populate_synthetic_data.py
fi

# Verify migration
echo ""
echo "🔍 Verifying migration..."
python << EOF
from sqlalchemy import create_engine, text
from app.config import DATABASE_URL

engine = create_engine(DATABASE_URL)
with engine.connect() as conn:
    print("\n📊 Database Summary:")
    print("="*50)
    print(f"  Classes:     {conn.execute(text('SELECT COUNT(*) FROM classes')).scalar()}")
    print(f"  Students:    {conn.execute(text('SELECT COUNT(*) FROM students')).scalar()}")
    print(f"  Faculty:     {conn.execute(text('SELECT COUNT(*) FROM faculty')).scalar()}")
    print(f"  Subjects:    {conn.execute(text('SELECT COUNT(*) FROM subjects')).scalar()}")
    print(f"  Assignments: {conn.execute(text('SELECT COUNT(*) FROM faculty_assignments')).scalar()}")
    print(f"  Sessions:    {conn.execute(text('SELECT COUNT(*) FROM active_sessions')).scalar()}")
    print(f"  Attendance:  {conn.execute(text('SELECT COUNT(*) FROM attendance')).scalar()}")
    print("="*50)
    
    # Check HNSW indexes
    result = conn.execute(text("""
        SELECT indexname FROM pg_indexes 
        WHERE tablename IN ('students', 'faculty') 
        AND indexname LIKE '%embedding%'
    """))
    indexes = result.fetchall()
    
    print("\n🚀 HNSW Indexes:")
    if indexes:
        for idx in indexes:
            print(f"  ✓ {idx[0]}")
    else:
        print("  ⚠️  No HNSW indexes found (may need manual creation)")
EOF

echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║              MIGRATION COMPLETED SUCCESSFULLY ✅               ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
echo "📋 Next Steps:"
echo "  1. Update API endpoints to use new models"
echo "  2. Update frontend to match new API structure"
echo "  3. Add connection pooling"
echo "  4. Add rate limiting"
echo "  5. Run load tests"
echo ""
echo "📖 See DATABASE_MIGRATION_GUIDE.md for details"
echo ""
