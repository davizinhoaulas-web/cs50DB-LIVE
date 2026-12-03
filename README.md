# CS50Db - Movie & Series Rating Platform
#### Video Demo: https://youtu.be/ZBnSdLglXAs
#### Description:

**CS50Db** is a full-stack web application inspired by IMDb and Disney+, developed as my Final Project for Harvard University's **CS50x: Introduction to Computer Science**. Designed with a sleek dark cinema theme, CS50Db allows users to switch between multiple profiles on the same device, customize their avatars, browse a curated catalog of movies and TV series sorted alphabetically from A to Z, search productions by title, genre, or cast member, explore rich detail pages featuring custom themed wallpapers, and publish 1-to-5 star ratings alongside written reviews.

---

## Project Motivation and Concept

Movies and television series are among the most popular forms of storytelling, yet many review platforms feel cluttered or lack personalization when multiple people share a single computer or browser session. My goal with **CS50Db** was to combine the structured metadata and community-driven scoring of **IMDb** with the clean, profile-based user experience of **Disney+**.

From the very first screen, users are greeted by a **"WHO IS REVIEWING?"** profile selector where registered accounts appear side by side with custom circular avatars, hover glow effects, and an official gold verification badge for the `ADMIN` account. Once inside, users can seamlessly toggle between **Movies** and **Series**, inspect critic scores from IMDb and Rotten Tomatoes, see where each title is available to stream, check cast lists, and contribute their own star ratings and reviews that dynamically recalculate the community average in real time.

---

## Key Features

1. **Disney+-Inspired Multi-Profile System & Custom Avatars (`/profiles`, `/profile`, `/register`):**
   - Instead of a generic landing page, unauthenticated visitors land directly on a profile selection screen displaying all local accounts with circular avatars and golden hover highlights.
   - New users can create a profile by picking an avatar, choosing a username, and setting a securely hashed password (`werkzeug.security`).
   - Logged-in users can update their avatar at any time from the `/profile` page, and their chosen picture appears both in the top navigation bar and next to every review they post.
   - The `ADMIN` account is distinguished across the interface by a custom gold SVG verification badge.

2. **Separate Catalogs for Movies & TV Series (`/` and `/series`):**
   - The top navigation bar lets users switch between **Movies** (featuring a custom clapperboard icon) and **Series**.
   - Both catalogs are automatically sorted alphabetically (`ORDER BY title ASC`) and display poster artwork, community average rating, release year, genre or season count, IMDb score, and Rotten Tomatoes Tomatometer score.
   - Upcoming titles without critic scores yet display an *"Aguardando estreia"* (*"Awaiting release"*) status badge along with their expected release date on the detail page.

3. **Unified Search by Title, Genre, or Cast Member:**
   - The search bar in the navigation header queries across both movies and series simultaneously using SQL `LIKE` matching against `title`, `genre`, and `cast_list`.
   - Searching for an actor such as *Charlie Cox*, *Tom Holland*, *James Marsden*, or *Robert Downey Jr.* returns every movie and series in the database in which that performer appears.

4. **Immersive Detail Pages with Custom Themed Wallpapers (`/movie/<int:movie_id>`):**
   - Clicking any title opens a dedicated detail page styled with a full-viewport fixed background wallpaper (`backdrop_url`) tailored specifically to that movie or series, layered beneath a dark gradient for crisp readability.
   - Each detail page presents the full poster, community rating badge, IMDb and Rotten Tomatoes badges, runtime or season count, synopsis, streaming availability (`where_to_watch`), main cast (`cast_list`), and a conditional golden awards callout box (`awards`) that renders only when a production has won or been nominated for major awards.

5. **Interactive 5-Star Rating & Review System:**
   - Users rate productions using custom interactive star icons (`ESTRELA.png`) built with pure CSS reverse-flex radio buttons, paired with a written comment.
   - Whenever a new review is submitted, SQLite's `AVG()` and `ROUND()` aggregate functions automatically recalculate the community score across both the catalog cards and the detail page.

---

## File Structure & Architecture

- **`app.py`**: The core Flask backend application. It configures server-side filesystem sessions (`flask_session`), connects to SQLite via `cs50.SQL`, enforces profile authentication on protected routes, handles user registration and password hashing, serves the Movies and Series catalogs, executes multi-field search queries, manages avatar updates, and processes review submissions.
- **`movies.db`**: The relational SQLite database containing two normalized tables:
  - `users`: Stores `id`, unique `username`, salted password `hash`, and selected `avatar` filename.
  - `movies`: Stores `id`, `title`, `year`, `genre`, `synopsis`, `poster_url`, `duration`, `where_to_watch`, `cast_list`, `awards`, `release_date`, `imdb_score`, `rt_score`, `media_type` (`'movie'` or `'series'`), `seasons`, and `backdrop_url`.
  - `reviews`: Stores `id`, foreign keys `user_id` and `movie_id`, integer `rating` (1–5), and `comment`.
- **`templates/layout.html`**: The master Jinja2 base template providing the custom favicon (`camerazinhaamarela.jpg`), responsive dark navigation bar (which centers the brand logo cleanly on the profile selector screen and expands with navigation tabs, search input, and user avatar once logged in), and educational copyright footer.
- **`templates/profiles.html` & `templates/profile.html`**: The Disney+-style profile switcher and avatar customization templates.
- **`templates/login.html` & `templates/register.html`**: Authentication templates with form validation and error feedback.
- **`templates/index.html`**: Reusable catalog grid template powering the Movies view, Series view, and unified search results.
- **`templates/movie.html`**: Detailed production view featuring dynamic CSS background wallpapers, metadata cards, star rating form, and community review feed.
- **`static/`**: Houses `styles.css` (custom dark theme, responsive CSS Grid layout, star rating hover mechanics, and golden profile glow animations) alongside organized subfolders for local posters, `static/avatars/`, and `static/wallpapers/`.

---

## Design Decisions & Challenges Overcome

One key architectural decision was storing both movies and TV series inside a unified `movies` table distinguished by a `media_type` column (`'movie'` vs `'series'`) and an optional `seasons` field. This prevented duplicate schemas, allowed the `reviews` foreign key relationship to work identically for both formats, and made cross-catalog actor searches simple and fast.

Another notable challenge involved image aspect ratios and asset reliability. Relying on external hotlinked poster URLs initially caused broken images and inconsistent cropping. Migrating all posters, avatars, icons, and widescreen wallpapers to local storage under `static/`, paired with `object-fit: contain` on catalog cards and `background-size: cover` with a dark gradient overlay on detail pages, guaranteed that studio logos on posters were never cropped and every detail page felt visually distinct.

---

## How to Run Locally

1. Ensure Python 3 and the required packages (`flask`, `flask-session`, `cs50`, `werkzeug`) are installed.
2. Navigate to the project root directory and start the Flask development server:
   ```bash
   flask run
   ```
3. Open the local URL in your browser, select or create a profile on the **"WHO IS REVIEWING?"** screen, and explore the catalog.
