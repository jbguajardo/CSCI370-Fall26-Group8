import os
import psycopg
import streamlit as st
import pandas as pd

def get_connection():
    return psycopg.connect(
        dbname = "course_db",
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host="localhost",
        port=5432
    )
    pass
def run_query(sql, params=()):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(sql, params)
    columns = [desc.name for desc in cur.description]
    rows = cur.fetchall()
    df = pd.DataFrame(rows, columns=columns)
    cur.close()
    conn.close()
    return df
    pass
def update_record(sql, params=()):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)

            if cur.rowcount != 1:
                raise ValueError("Expected to update exactly one record.")

        conn.commit()
    cur.close()
    conn.close()
    pass
def insert_record(sql, params=()):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)

            if cur.rowcount != 1:
                raise ValueError("Expected to insert exactly one record.")

        conn.commit()
    cur.close()
    conn.close()
    pass
def delete_record(sql, params=()):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)

            if cur.rowcount != 1:
                raise ValueError("Expected to delete exactly one record.")

        conn.commit()
    cur.close()
    conn.close()    
    pass
def confirm_delete(table, id_column, record_id, record_name):

    # Only allow these specific tables and ID columns
    allowed_tables = {
        "books": "book_id",
        "adaptations": "adaptation_id",
        "finances": "movie_id"
    }
    if allowed_tables.get(table) != id_column:
        st.error("Invalid table or ID column.")
        return

    st.warning(
        f"Are you sure you want to delete {record_name}?"
    )
    st.write("This action cannot be undone.")

    col1, col2 = st.columns(2)

    with col1:
        confirmed = st.button(
            "Confirm Delete",
            key=f"confirm_{table}_{record_id}",
            type="primary"
        )
    with col2:
        cancelled = st.button(
            "Cancel",
            key=f"cancel_{table}_{record_id}"
        )
    if cancelled:
        st.session_state.pop(f"delete_{table}_id", None)
        st.session_state.pop(f"delete_{table}_name", None)

        st.rerun()
    if confirmed:
        try:
            sql = f"""
                DELETE FROM {table}
                WHERE {id_column} = %s;
            """

            delete_record(sql, (record_id,))

            # Clear deletion state
            st.session_state.pop(f"delete_{table}_id", None)
            st.session_state.pop(f"delete_{table}_name", None)

            # Close any open edit form for the deleted record
            edit_keys = {
                "books": "selected_book_id",
                "adaptations": "selected_adaptation_id",
                "finances": "selected_movie_id"
            }

            edit_key = edit_keys[table]

            if st.session_state.get(edit_key) == record_id:
                st.session_state[edit_key] = None

            st.session_state[f"{table}_deleted"] = True
            st.rerun()
        except (psycopg.Error, ValueError) as e:
            st.error(f"Could not delete record: {e}")
    pass
st.set_page_config(
    page_title="Books, Adaptations & Finances",
    layout="wide"
)
st.sidebar.title("Group 8 Project")
st.sidebar.divider()
page = st.sidebar.radio(
    "Navigation",
    ["Home", "Books", "Adaptations", "Finances"],
    key="page"
)
def change_page(page_name):
    st.session_state.page = page_name

#Home page
if page == "Home":
    st.title("Books, Adaptations & Finance System")
    st.header("Welcome!")
    st.write("Choose an option from the menu.")

    col1, col2 = st.columns(2)

    with col1:
        st.button(
            "Books",
            width="stretch",
            on_click=change_page,
            args=("Books",)
        )

    with col2:
        st.button(
            "Adaptations",
            width="stretch",
            on_click=change_page,
            args=("Adaptations",)
        )

    st.button(
        "Finances",
        width="stretch",
        on_click=change_page,
        args=("Finances",)
    )

#Books page
elif page == "Books":
    st.title("Books")
    st.write("View, search, and manage books in the database.")
    
    #Add a Book record
    with st.expander("+ Add Book"):

        with st.form("add_book_form", clear_on_submit=True):

            book_id = st.text_input("Book ID")
            title = st.text_input("Title")
            author = st.text_input("Author")

            publication_year = st.number_input(
                "Publication Year",
                value=None,
                step=1
            )

            page_count = st.number_input(
                "Page Count",
                value=None,
                min_value=0,
                step=1
            )

            categories = st.text_input("Categories")
            description = st.text_area("Description")
            themes = st.text_input("Themes")
            archetypes = st.text_input("Character Archetypes")

            submitted = st.form_submit_button(
                "Add Book",
                type="primary"
            )

            if submitted:

                if not book_id.strip() or not title.strip():
                    st.error("Book ID and title are required.")

                else:
                    try:
                        sql = """
                            INSERT INTO books (
                                book_id,
                                title,
                                author,
                                publication_year,
                                page_count,
                                categories,
                                description,
                                themes,
                                character_archetypes
                            )
                            VALUES (
                                %s, %s, %s, %s, %s,
                                %s, %s, %s, %s
                            );
                        """

                        params = (
                            book_id.strip(),
                            title.strip(),
                            author or None,
                            publication_year,
                            page_count,
                            categories or None,
                            description or None,
                            themes or None,
                            archetypes or None
                        )

                        insert_record(sql, params)

                        st.success("Book added successfully!")

                    except (psycopg.Error, ValueError) as e:
                        st.error(f"Could not add book: {e}")

    # Search and display books
    search_by = st.selectbox(
        "Search by",
        ["Title", "Author", "Category"]
    )

    search = st.text_input("Enter search")

    columns = {
        "Title": "title",
        "Author": "author",
        "Category": "categories"
    }

    col1, col2 = st.columns(2)

    with col1:
        show_all = st.button("Show All Books")

    with col2:
        search_books = st.button("Search Books")

    try:
        sql = """
            SELECT book_id, title, author,
                   publication_year, page_count, categories
            FROM books
        """

        if show_all:
            sql += " ORDER BY title;"
            df = run_query(sql)
            st.dataframe(df, width="stretch")

        elif search_books:
            sql += f"""
                WHERE {columns[search_by]} ILIKE %s
                ORDER BY title;
            """

            df = run_query(sql, ("%" + search + "%",))
            st.dataframe(df, width="stretch")

    except psycopg.Error:
        st.error("Could not retrieve books.")

    # Edit book details
    st.divider()
    st.header("Edit Book Details")
    st.write("Search for the book you want to edit.")

    if "selected_book_id" not in st.session_state:
        st.session_state.selected_book_id = None

    # Search for a book
    edit_search = st.text_input(
        "Search by title or author",
        key="edit_book_search"
    )

    try:
        if edit_search.strip():
            sql = """
                SELECT book_id, title, author
                FROM books
                WHERE title ILIKE %s
                   OR author ILIKE %s
                ORDER BY title, book_id
                LIMIT 50;
            """
            search_value = "%" + edit_search.strip() + "%"

            books = run_query(
                sql,
                (search_value, search_value)
            )

            # Display matching books
            if not books.empty:
                st.subheader("Search Results")

                for i, row in books.iterrows():
                    col1, col2, col3 = st.columns([4, 1, 1])

                    with col1:
                        st.write(f"**{row['title']}**")
                        st.caption(
                            f"{row['author']} | ID: {row['book_id']}"
                        )
                    with col2:
                        if st.button(
                            "Edit",
                            key=f"edit_book_{row['book_id']}_{i}"):
                            st.session_state.selected_book_id = (
                                row["book_id"]
                            )
                    with col3:
                        if st.button(
                            "Delete",
                            key=f"delete_book_{row['book_id']}_{i}"):
                            st.session_state.delete_books_id = (
                                row["book_id"]
                            )
                            st.session_state.delete_books_name = (
                                row["title"]
                            )

                    st.divider()

            else:
                st.info("No matching books found.")

        # Retrieve selected book
        if st.session_state.selected_book_id is not None:

            sql = """
                SELECT book_id, title, author,
                       publication_year, page_count,
                       categories, description, themes,
                       character_archetypes
                FROM books
                WHERE book_id = %s;
            """

            selected = run_query(
                sql,
                (st.session_state.selected_book_id,)
            )

            if len(selected) == 1:

                book = selected.iloc[0]

                st.subheader(f"Editing: {book['title']}")

                # Edit form
                with st.form(
                    key=f"edit_form_{book['book_id']}"):

                    st.text_input(
                        "Book ID",
                        value=str(book["book_id"]),
                        disabled=True
                    )

                    title = st.text_input(
                        "Title",
                        value=book["title"]
                    )

                    author = st.text_input(
                        "Author",
                        value=book["author"]
                    )

                    publication_year = st.number_input(
                        "Publication Year",
                        value=None
                        if pd.isna(book["publication_year"])
                        else int(book["publication_year"]),
                    )

                    page_count = st.number_input(
                        "Page Count",
                        value=None
                        if pd.isna(book["page_count"])
                        else int(book["page_count"]),
                        min_value=0,
                    )

                    categories = st.text_input(
                        "Categories",
                        value=book["categories"]
                    )

                    description = st.text_area(
                        "Description",
                        value=book["description"]
                    )

                    themes = st.text_input(
                        "Themes",
                        value=book["themes"]
                    )

                    archetypes = st.text_input(
                        "Character Archetypes",
                        value=book["character_archetypes"]
                    )

                    col1, col2 = st.columns(2)

                    with col1:
                        saved = st.form_submit_button(
                            "Save Changes",
                            type="primary"
                        )

                    with col2:
                        cancelled = st.form_submit_button(
                            "Cancel"
                        )

                    # Cancel editing
                    if cancelled:
                        st.session_state.selected_book_id = None
                        st.rerun()

                    # Save changes to PostgreSQL
                    if saved:

                        sql = """
                            UPDATE books
                            SET title = %s,
                                author = %s,
                                publication_year = %s,
                                page_count = %s,
                                categories = %s,
                                description = %s,
                                themes = %s,
                                character_archetypes = %s
                            WHERE book_id = %s;
                        """

                        params = (
                            title,
                            author,
                            publication_year,
                            page_count,
                            categories,
                            description,
                            themes,
                            archetypes,
                            book["book_id"]
                        )

                        update_record(sql, params)

                        st.session_state.selected_book_id = None
                        st.session_state.book_updated = True

                        st.rerun()

            else:
                st.error(
                    "Could not uniquely identify the selected book."
                )

        # Confirmation message
        if st.session_state.get("book_updated", False):
            st.success("Book updated successfully!")
            st.session_state.book_updated = False

    except (psycopg.Error, ValueError) as e:
        st.error(f"Could not retrieve or update book: {e}")

    # Delete confirmation
    if st.session_state.get("delete_books_id") is not None:
        confirm_delete(
            "books",
            "book_id",
            st.session_state.delete_books_id,
            st.session_state.delete_books_name
        )
    if st.session_state.pop("books_deleted", False):
        st.success("Book deleted successfully!")

#Adaptations
elif page == "Adaptations":
    st.title("Adaptations")
    st.write("View, search, and manage book adaptations.")

    #Add an adaptation
    with st.expander("+ Add Adaptation"):

        with st.form("add_adaptation_form", clear_on_submit=True):

            adaptation_id = st.number_input(
                "Adaptation ID",
                value=None,
                min_value=1,
                step=1
            )
            gut_id = st.text_input("Gutenberg ID")
            book_id = st.number_input(
                "Book ID",
                value=None,
                step=1
            )
            title = st.text_input("Title")
            author = st.text_input("Author")
            publication_year = st.number_input(
                "Publication Year",
                value=None,
                step=1
            )
            genre = st.text_input("Genre")
            chapter_no = st.number_input(
                "Chapter Number",
                value=None,
                min_value=0,
                step=1
            )
            original_excerpt = st.text_area(
                "Original Excerpt",
                height=150
            )
            normalized_text = st.text_area(
                "Normalized Text",
                height=150
            )
            submitted = st.form_submit_button(
                "Add Adaptation",
                type="primary"
            )

            if submitted:
                if adaptation_id is None or not title.strip():
                    st.error("Adaptation ID and title are required.")
                else:
                    try:
                        sql = """
                            INSERT INTO adaptations (
                                adaptation_id,
                                gut_id,
                                book_id,
                                title,
                                author,
                                publication_year,
                                genre,
                                chapter_no,
                                original_excerpt,
                                normalized_text
                            )
                            VALUES (
                                %s, %s, %s, %s, %s,
                                %s, %s, %s, %s, %s
                            );
                        """
                        params = (
                            adaptation_id,
                            gut_id or None,
                            book_id,
                            title.strip(),
                            author or None,
                            publication_year,
                            genre or None,
                            chapter_no or None,
                            original_excerpt or None,
                            normalized_text or None
                        )
                        insert_record(sql, params)

                        st.success(
                            "Adaptation added successfully!"
                        )
                    except (psycopg.Error, ValueError) as e:
                        st.error(f"Could not add adaptation: {e}")

    # Search and display adaptations
    search_by = st.selectbox(
        "Search by",
        ["Title", "Author", "Genre"]
    )
    search = st.text_input("Enter search")

    columns = {
        "Title": "title",
        "Author": "author",
        "Genre": "genre"
    }
    col1, col2 = st.columns(2)

    with col1:
        show_all = st.button("Show All Adaptations")
    with col2:
        search_adaptations = st.button("Search Adaptations")
    try:
        sql = """
            SELECT adaptation_id, title, author,
                   publication_year, genre, chapter_no
            FROM adaptations
        """
        if show_all:
            sql += " ORDER BY title;"
            df = run_query(sql)
            st.dataframe(df, width="stretch")
        elif search_adaptations:
            sql += f"""
                WHERE {columns[search_by]} ILIKE %s
                ORDER BY title;
            """
            df = run_query(sql, ("%" + search + "%",))
            st.dataframe(df, width="stretch")

    except psycopg.Error:
        st.error("Could not retrieve adaptations.")

    # Edit adaptation details
    st.divider()
    st.header("Edit Adaptation Details")
    st.write("Search for the adaptation you want to edit.")

    if "selected_adaptation_id" not in st.session_state:
        st.session_state.selected_adaptation_id = None

    if st.session_state.pop("adaptation_updated", False):
        st.success("Adaptation updated successfully!")

    edit_search = st.text_input(
        "Search by title or author",
        key="edit_adaptation_search"
    )

    try:
        if edit_search.strip():

            sql = """
                SELECT adaptation_id, title, author, chapter_no
                FROM adaptations
                WHERE title ILIKE %s
                   OR author ILIKE %s
                ORDER BY title, chapter_no, adaptation_id
                LIMIT 50;
            """
            search_value = "%" + edit_search.strip() + "%"
            adaptations = run_query(
                sql,
                (search_value, search_value)
            )
            # Display matching adaptations
            if not adaptations.empty:
                st.subheader("Search Results")

                for i, row in adaptations.iterrows():
                    col1, col2, col3 = st.columns([4, 1, 1])

                    with col1:
                        st.write(f"**{row['title']}**")
                        st.caption(
                            f"{row['author']}"
                        )
                    with col2:
                        if st.button(
                            "Edit",
                            key=f"edit_adaptation_{row['adaptation_id']}_{i}"):
                            st.session_state.selected_adaptation_id = int(
                                row["adaptation_id"]
                            )
                    with col3:
                        if st.button(
                            "Delete",
                            key=f"delete_adaptation_{row['adaptation_id']}_{i}"):
                            st.session_state.delete_adaptations_id = int(
                                row["adaptation_id"]
                            )
                            st.session_state.delete_adaptations_name = (
                                f"{row['title']} - "
                                f"Chapter {row['chapter_no']}"
                            )
                    st.divider()
            else:
                st.info("No matching adaptations found.")

        # Retrieve selected adaptation
        if st.session_state.selected_adaptation_id is not None:

            sql = """
                SELECT adaptation_id, title, author,
                       publication_year, genre, chapter_no,
                       original_excerpt, normalized_text
                FROM adaptations
                WHERE adaptation_id = %s;
            """
            selected = run_query(
                sql,
                (st.session_state.selected_adaptation_id,)
            )

            if len(selected) == 1:

                adaptation = selected.iloc[0]
                st.subheader(f"Editing: {adaptation['title']}")

                # Edit form
                with st.form(
                    key=f"edit_adaptation_form_{adaptation['adaptation_id']}"):
                    st.text_input(
                        "Adaptation ID",
                        value=str(adaptation["adaptation_id"]),
                        disabled=True
                    )
                    title = st.text_input(
                        "Title",
                        value=adaptation["title"]
                    )
                    author = st.text_input(
                        "Author",
                        value=adaptation["author"]
                    )
                    publication_year = st.number_input(
                        "Publication Year",
                        value=None
                        if pd.isna(adaptation["publication_year"])
                        else int(adaptation["publication_year"]),
                        step=1
                    )
                    genre = st.text_input(
                        "Genre",
                        value=adaptation["genre"]
                    )
                    chapter = st.number_input(
                        "Chapter Number",
                        value=None
                        if pd.isna(adaptation["chapter_no"])
                        else int(adaptation["chapter_no"]),
                        min_value=0,
                        step=1
                    )
                    excerpt = st.text_area(
                        "Original Excerpt",
                        value=adaptation["original_excerpt"],
                        height=200
                    )
                    normalized = st.text_area(
                        "Normalized Text",
                        value=adaptation["normalized_text"],
                        height=200
                    )
                    col1, col2 = st.columns(2)

                    with col1:
                        saved = st.form_submit_button(
                            "Save Changes",
                            type="primary"
                        )
                    with col2:
                        cancelled = st.form_submit_button(
                            "Cancel"
                        )
                    # Cancel editing
                    if cancelled:
                        st.session_state.selected_adaptation_id = None
                        st.rerun()

                    # Save changes to PostgreSQL
                    if saved:

                        sql = """
                            UPDATE adaptations
                            SET title = %s,
                                author = %s,
                                publication_year = %s,
                                genre = %s,
                                chapter_no = %s,
                                original_excerpt = %s,
                                normalized_text = %s
                            WHERE adaptation_id = %s;
                        """

                        params = (
                            title,
                            author,
                            publication_year,
                            genre,
                            chapter,
                            excerpt,
                            normalized,
                            int(adaptation["adaptation_id"])
                        )
                        update_record(sql, params)

                        st.session_state.selected_adaptation_id = None
                        st.session_state.adaptation_updated = True

                        st.rerun()
            else:
                st.error(
                    "Could not uniquely identify the selected adaptation."
                )

    except (psycopg.Error, ValueError) as e:
        st.error(f"Could not retrieve or update adaptation: {e}")

    # Delete confirmation
    if st.session_state.get("delete_adaptations_id") is not None:
        confirm_delete(
            "adaptations",
            "adaptation_id",
            st.session_state.delete_adaptations_id,
            st.session_state.delete_adaptations_name
        )
    if st.session_state.pop("adaptations_deleted", False):
        st.success("Adaptation deleted successfully!")

#Finances page
elif page == "Finances":
    st.title("Finances")
    st.write("Explore and manage movie financial records.")

    #Add a finance record
    with st.expander("+ Add Financial Record"):
        with st.form("add_finance_form", clear_on_submit=True):
            movie_id = st.number_input(
                "Movie ID",
                value=None,
                min_value=1,
                step=1
            )
            number = movie_id
            movie_name = st.text_input("Movie Name")
            release_date = st.date_input(
                "Release Date",
                value=None
            )
            budget = st.number_input(
                "Budget ($)",
                value=None,
                min_value=0,
                step=1000
            )
            domestic_gross = st.number_input(
                "Domestic Gross ($)",
                value=None,
                min_value=0,
                step=1000
            )
            worldwide_gross = st.number_input(
                "Worldwide Gross ($)",
                value=None,
                min_value=0,
                step=1000
            )
            submitted = st.form_submit_button(
                "Add Financial Record",
                type="primary"
            )

            if submitted:
                if movie_id is None or not movie_name.strip():
                    st.error("Movie ID and movie name are required.")
                else:
                    try:
                        sql = """
                            INSERT INTO finances (
                                movie_id,
                                number,
                                release_date,
                                movie_name,
                                budget,
                                domestic_gross,
                                worldwide_gross
                            )
                            VALUES (
                                %s, %s, %s, %s, %s, %s, %s
                            );
                        """
                        params = (
                            movie_id,
                            number,
                            release_date,
                            movie_name.strip(),
                            budget,
                            domestic_gross,
                            worldwide_gross
                        )
                        insert_record(sql, params)

                        st.success(
                            "Financial record added successfully!"
                        )
                    except (psycopg.Error, ValueError) as e:
                        st.error(
                            f"Could not add financial record: {e}"
                        )


    # Search and display financial records
    search = st.text_input("Search by movie title")

    col1, col2, col3 = st.columns(3)

    with col1:
        show_all = st.button("Show All Finances")

    with col2:
        search_movies = st.button("Search Movies")

    with col3:
        show_top20 = st.button("Top 20 Adaptations")

    try:
        sql = """
            SELECT movie_name, release_date, budget,
                   domestic_gross, worldwide_gross,
                   (worldwide_gross - budget) AS profit
            FROM finances
        """

        if show_all:
            sql += " ORDER BY movie_name;"
            df = run_query(sql)
            st.dataframe(df, width="stretch")

        elif search_movies:
            sql += """
                WHERE movie_name ILIKE %s
                ORDER BY movie_name;
            """

            df = run_query(sql, ("%" + search + "%",))
            st.dataframe(df, width="stretch")

        elif show_top20:
            sql = """
                SELECT *
                FROM top_20_adaptations
                ORDER BY profit DESC;
            """

            df = run_query(sql)
            st.dataframe(df, width="stretch")

    except psycopg.Error:
        st.error("Could not retrieve financial records.")

    # Compare profitability by publication year
    st.divider()
    st.header("Compare Profitability by Publication Year")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Period 1")

        start_year1 = st.number_input(
            "Start Year",
            value=0,
            step=1,
            key="start1"
        )
        end_year1 = st.number_input(
            "End Year",
            value=0,
            step=1,
            key="end1"
        )

    with col2:
        st.subheader("Period 2")
        start_year2 = st.number_input(
            "Start Year",
            value=0,
            step=1,
            key="start2"
        )
        end_year2 = st.number_input(
            "End Year",
            value=0,
            step=1,
            key="end2"
        )

    if st.button("Compare Profitability"):
        if start_year1 > end_year1 or start_year2 > end_year2:
            st.error(
                "Start year cannot be greater than end year."
            )
        else:
            try:
                sql = """
                    WITH year_ranges AS (
                        SELECT 'Period 1' AS period,
                               %s AS start_year,
                               %s AS end_year
                        UNION ALL
                        SELECT 'Period 2',
                               %s,
                               %s
                    )
                    SELECT
                        y.period,
                        y.start_year,
                        y.end_year,
                        COUNT(DISTINCT f.movie_id) AS movie_count,
                        ROUND(AVG(f.worldwide_gross - f.budget), 2)
                            AS average_profit,
                        SUM(f.worldwide_gross - f.budget)
                            AS total_profit
                    FROM year_ranges y
                    LEFT JOIN finances f
                        ON f.budget IS NOT NULL
                        AND f.worldwide_gross IS NOT NULL
                        AND EXISTS (
                            SELECT 1
                            FROM books b
                            WHERE b.publication_year
                                BETWEEN y.start_year AND y.end_year
                            AND (
                                LOWER(TRIM(f.movie_name)) =
                                LOWER(TRIM(b.title))
                                OR STARTS_WITH(
                                    LOWER(TRIM(f.movie_name)),
                                    LOWER(TRIM(b.title)) || ': '
                                )
                            )
                        )
                    GROUP BY y.period, y.start_year, y.end_year
                    ORDER BY y.period;
                """

                params = (
                    start_year1,
                    end_year1,
                    start_year2,
                    end_year2
                )
                df = run_query(sql, params)

                st.dataframe(df, use_container_width=True)

                st.subheader("Average Profit Comparison")

                chart_df = df.copy()
                chart_df["average_profit"] = pd.to_numeric(
                    chart_df["average_profit"]
                )

                st.bar_chart(
                    chart_df,
                    x="period",
                    y="average_profit",
                    color="#7DA572"
                )

            except psycopg.Error:
                st.error("Could not compare profitability.")

    # Edit financial details
    st.divider()
    st.header("Edit Financial Details")
    st.write("Search for the movie you want to edit.")

    if "selected_movie_id" not in st.session_state:
        st.session_state.selected_movie_id = None

    if st.session_state.pop("finance_updated", False):
        st.success("Financial record updated successfully!")

    edit_search = st.text_input(
        "Search by movie title",
        key="edit_movie_search"
    )

    try:
        if edit_search.strip():

            sql = """
                SELECT movie_id, movie_name, release_date
                FROM finances
                WHERE movie_name ILIKE %s
                ORDER BY movie_name, movie_id
                LIMIT 50;
            """
            search_value = "%" + edit_search.strip() + "%"
            movies = run_query(sql, (search_value,))

            # Display matching movies
            if not movies.empty:
                st.subheader("Search Results")

                for i, row in movies.iterrows():
                    col1, col2, col3 = st.columns([4, 1, 1])
                    with col1:
                        st.write(f"**{row['movie_name']}**")
                        st.caption(
                            f"Release Date: {row['release_date']} | "
                            f"ID: {row['movie_id']}"
                        )
                    with col2:
                        if st.button(
                            "Edit",
                            key=f"edit_movie_{row['movie_id']}_{i}"):
                            st.session_state.selected_movie_id = int(
                                row["movie_id"]
                            )

                    with col3:
                        if st.button(
                            "Delete",
                            key=f"delete_movie_{row['movie_id']}_{i}"):
                            st.session_state.delete_finances_id = int(
                                row["movie_id"]
                            )
                            st.session_state.delete_finances_name = (
                                row["movie_name"]
                            )
                    st.divider()
            else:
                st.info("No matching movies found.")

        # Retrieve selected movie
        if st.session_state.selected_movie_id is not None:
            sql = """
                SELECT movie_id, movie_name, release_date,
                       budget, domestic_gross, worldwide_gross
                FROM finances
                WHERE movie_id = %s;
            """

            selected = run_query(
                sql,
                (st.session_state.selected_movie_id,)
            )

            if len(selected) == 1:
                movie = selected.iloc[0]

                st.subheader(f"Editing: {movie['movie_name']}")

                # Edit form
                with st.form(
                    key=f"edit_movie_form_{movie['movie_id']}"):

                    st.text_input(
                        "Movie ID",
                        value=str(movie["movie_id"]),
                        disabled=True
                    )

                    name = st.text_input(
                        "Movie Name",
                        value=movie["movie_name"]
                    )

                    release_date = st.date_input(
                        "Release Date",
                        value=None
                        if pd.isna(movie["release_date"])
                        else movie["release_date"]
                    )

                    budget = st.number_input(
                        "Budget ($)",
                        value=None
                        if pd.isna(movie["budget"])
                        else int(movie["budget"]),
                        min_value=0,
                        step=1000
                    )

                    domestic = st.number_input(
                        "Domestic Gross ($)",
                        value=None
                        if pd.isna(movie["domestic_gross"])
                        else int(movie["domestic_gross"]),
                        min_value=0,
                        step=1000
                    )

                    worldwide = st.number_input(
                        "Worldwide Gross ($)",
                        value=None
                        if pd.isna(movie["worldwide_gross"])
                        else int(movie["worldwide_gross"]),
                        min_value=0,
                        step=1000
                    )

                    # Display calculated profit before editing
                    if (
                        pd.notna(movie["worldwide_gross"])
                        and pd.notna(movie["budget"])):
                        profit = (
                            int(movie["worldwide_gross"])
                            - int(movie["budget"])
                        )

                        st.metric(
                            "Current Estimated Profit",
                            f"${profit:,}"
                        )

                    col1, col2 = st.columns(2)

                    with col1:
                        saved = st.form_submit_button(
                            "Save Changes",
                            type="primary"
                        )

                    with col2:
                        cancelled = st.form_submit_button(
                            "Cancel"
                        )

                    # Cancel editing
                    if cancelled:
                        st.session_state.selected_movie_id = None
                        st.rerun()

                    # Save changes to PostgreSQL
                    if saved:
                        sql = """
                            UPDATE finances
                            SET movie_name = %s,
                                release_date = %s,
                                budget = %s,
                                domestic_gross = %s,
                                worldwide_gross = %s
                            WHERE movie_id = %s;
                        """
                        params = (
                            name,
                            release_date,
                            budget,
                            domestic,
                            worldwide,
                            int(movie["movie_id"])
                        )
                        update_record(sql, params)

                        st.session_state.selected_movie_id = None
                        st.session_state.finance_updated = True
                        st.rerun()
            else:
                st.error(
                    "Could not uniquely identify the selected movie."
                )
    except (psycopg.Error, ValueError) as e:
        st.error(f"Could not retrieve or update financial record: {e}")

    # Delete confirmation
    if st.session_state.get("delete_finances_id") is not None:
        confirm_delete(
            "finances",
            "movie_id",
            st.session_state.delete_finances_id,
            st.session_state.delete_finances_name
        )
    if st.session_state.pop("finances_deleted", False):
        st.success("Financial record deleted successfully!")