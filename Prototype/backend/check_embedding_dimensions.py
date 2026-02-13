import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import json # To parse the vector string from the database

def check_embedding_dimensions():
    # Load environment variables from .env file
    load_dotenv()

    DATABASE_URL = os.getenv("DATABASE_URL")
    if not DATABASE_URL:
        print("Error: DATABASE_URL environment variable not set.")
        return

    # Setup database connection
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()

    print("Checking face_embedding dimensions in the 'users' table...")

    try:
        # Query all user IDs and their face_embeddings
        # Note: pgvector stores vectors as text, so we'll need to parse them as JSON
        result = db.execute(text("SELECT id, full_name, face_embedding FROM users")).fetchall()

        total_users = len(result)
        correct_dimension_count = 0
        null_embedding_count = 0
        incorrect_dimension_users = []

        for user_id, full_name, embedding_str in result:
            if embedding_str is None:
                null_embedding_count += 1
            else:
                try:
                    # pgvector stores vector as string like "[1.0, 2.0, ...]"
                    embedding_list = json.loads(embedding_str)
                    if len(embedding_list) == 128:
                        correct_dimension_count += 1
                    else:
                        incorrect_dimension_users.append({
                            "id": user_id,
                            "full_name": full_name,
                            "actual_dimension": len(embedding_list)
                        })
                except json.JSONDecodeError:
                    incorrect_dimension_users.append({
                        "id": user_id,
                        "full_name": full_name,
                        "error": "Failed to parse embedding string"
                    })
                except Exception as e:
                    incorrect_dimension_users.append({
                        "id": user_id,
                        "full_name": full_name,
                        "error": f"Unexpected error: {e}"
                    })

        print("\n--- Summary ---")
        print(f"Total users: {total_users}")
        print(f"Users with correct (128-dim) embeddings: {correct_dimension_count}")
        print(f"Users with NULL embeddings: {null_embedding_count}")

        if incorrect_dimension_users:
            print(f"Users with INCORRECT dimensions or parse errors: {len(incorrect_dimension_users)}")
            for user_info in incorrect_dimension_users:
                if "error" in user_info:
                    print(f"  ID: {user_info['id']}, Name: {user_info['full_name']}, Error: {user_info['error']}")
                else:
                    print(f"  ID: {user_info['id']}, Name: {user_info['full_name']}, Found: {user_info['actual_dimension']} dimensions")
            print("\nAction required: Investigate users with incorrect embedding dimensions.")
        else:
            print("All non-NULL embeddings have the correct 128 dimensions.")

    except Exception as e:
        print(f"An unexpected error occurred during database query: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    check_embedding_dimensions()
