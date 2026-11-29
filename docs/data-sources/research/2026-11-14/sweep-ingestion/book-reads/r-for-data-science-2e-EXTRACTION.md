# Extraction Dossier: R for Data Science, 2nd edition

## Bibliographic identity

- Title: R for Data Science, 2nd edition (subtitle: Import, Tidy, Transform, Visualize, and Model Data; the modeling clause survives in the subtitle although the 2nd edition removed the modeling chapters, see the scope note)
- Authors: Hadley Wickham, Mine Cetinkaya-Rundel and Garrett Grolemund
- Edition read: 2nd edition, O'Reilly Media, 2023. Fingerprint: the preface to the second edition in the authors' own source, the chapter set (29 numbered chapters including the new Arrow, Databases, Spreadsheets, Rectangling and Web scraping chapters), and the native pipe and current tidyverse conventions throughout.
- Source: Garrett's supplied link was NOT this book. It was an 8 page A1 poster (139,276 bytes, produced in Serif PagePlus, author field Jules Rutley) paraphrasing the book's themes at poster depth, saved as links-2026-11-28/r4ds-2e.pdf with text at text/r4ds-poster-rutley.txt (10,260 characters, read in full; it carries no usable book content beyond confirming the book's identity, its CC BY-NC-ND 3.0 license and its chapter themes). The book itself was read from the authors' official source, the hadley/r4ds GitHub repository, which is the Quarto source of r4ds.hadley.nz, where the book is and will always be free under CC BY-NC-ND 3.0 (the book's own statement, line 15 of the consolidated text). That is the single alternate route, and it is the authors' own channel.
- Local files: text/r-for-data-science-2e.txt (789,331 characters, consolidated from the 31 chapter .qmd files in _quarto.yml book order, read end to end; working notes in notes-r4ds.md). The poster file remains on disk as the record of what the supplied link actually served.
- Standing in the library: the wave 4 dig proved the data manipulation shelf absent as a discipline (no McKinney, no VanderPlas, no R for Data Science in any form). This closes the R half of that gap; the Python half (McKinney, VanderPlas, Ramalho) remains on the needed list.

## Full extraction

The notes below carry the complete chapter map (one line per chapter for all 31 files), the per chapter load bearing specifics (packages, key functions, datasets, printed rules of thumb, and 1st to 2nd edition changes as the preface states them), and the honest not covered list.


## 1. Complete chapter map

Preface to the second edition: states what changed since the first edition, including the removal of the modeling part and the switch from R Markdown to Quarto.

Introduction (unnumbered): defines the data science workflow as import, tidy, transform, visualize, model, and communicate, surrounded by programming, and sets out prerequisites and what the book will not teach.

Chapter 1, Data visualization: builds first plots with ggplot2 on the Palmer penguins data, covering aesthetic mappings, geoms, distributions, relationships, faceting, and saving plots.

Chapter 2, Workflow: basics: R as a calculator, object assignment, naming rules, comments, and calling functions in the console.

Chapter 3, Data transformation: the core dplyr verbs for rows, columns, and groups, plus the native pipe, worked on the nycflights13 flights data.

Chapter 4, Workflow: code style: the tidyverse style guide in brief, covering names, spaces, pipe layout, ggplot2 layout, and sectioning comments, with the styler package as the automatic fixer.

Chapter 5, Data tidying: defines tidy data with three rules and teaches pivot_longer and pivot_wider for reshaping messy tables into that form.

Chapter 6, Workflow: scripts and projects: the RStudio script editor, keyboard shortcuts, diagnostics, RStudio projects, relative paths, and why setwd and clearing the workspace are bad practice.

Chapter 7, Data import: readr for CSV and other delimited files, column type guessing and control, reading many files at once, writing CSV and RDS files, and manual data entry with tibble and tribble.

Chapter 8, Workflow: getting help: searching, reading help files, and making a minimal reproducible example with the reprex package.

Chapter 9, Layers: the full layered grammar of graphics in ggplot2, covering aesthetics, geoms, facets, statistical transformations, position adjustments, and coordinate systems.

Chapter 10, Exploratory data analysis: a question driven process for investigating variation and covariation, unusual values, and patterns, with modeling mentioned only as a pointer onward.

Chapter 11, Communication: turning exploratory ggplot2 plots into presentation plots with labels, annotations, scales, themes, and multi plot layouts via patchwork.

Chapter 12, Logical vectors: comparisons, Boolean algebra, logical summaries, and conditional transformations with if_else and case_when.

Chapter 13, Numbers: making numbers, counts, numeric transformations such as ranking and offsets, general transformations, and numeric summaries including center, spread, and position.

Chapter 14, Strings: stringr basics, creating strings from data with str_glue and str_c, extracting data from strings, and working with letters and non English text.

Chapter 15, Regular expressions: pattern matching with stringr, covering pattern basics, the key detection, counting, extraction, and replacement functions, pattern details and control, and regex use in other tools.

Chapter 16, Factors: the forcats package for categorical variables, covering factor creation, the General Social Survey data, reordering levels by data, and recoding levels.

Chapter 17, Dates and times: lubridate for dates, date times, components, time spans (durations, periods, intervals), and time zones, worked mostly on flights data.

Chapter 18, Missing values: explicit versus implicit missing values, NA propagation and power, coalesce and na_if, complete and fill for making implicit values explicit, and empty groups in factors.

Chapter 19, Joins: keys, mutating joins, filtering joins, how joins work row by row, and the new non equi joins including rolling joins.

Chapter 20, Spreadsheets: reading and writing Excel files with readxl and writexl, and Google Sheets with googlesheets4, including the messy formatting problems real spreadsheets contain.

Chapter 21, Databases: DBI connections, dbplyr as a dplyr to SQL translator, lazy tables, collect, writing SQL directly, and which dplyr verbs and functions translate.

Chapter 22, Arrow: parquet as a fast binary alternative to CSV, arrow open_dataset for larger than memory data, partitioning with write_dataset, and handing data to duckdb.

Chapter 23, Hierarchical data: rectangling nested lists and JSON into tibbles with unnest_wider, unnest_longer, and hoist, using repurrrsive data and jsonlite.

Chapter 24, Web scraping: rvest for static HTML, CSS selectors, tables, and forms of extraction, plus the ethics and legality of scraping and a note that dynamic sites need other tools.

Chapter 25, Functions: writing vector, data frame, and plot functions, return values, argument checks, dot dot dot, lazy evaluation, and tidy evaluation with embracing for wrapping dplyr and ggplot2.

Chapter 26, Iteration: across for applying one transformation to many columns, map and the purrr family for lists and files, reading many files, saving many outputs, and walk functions for side effects.

Chapter 27, A field guide to base R: subsetting with brackets, dollar sign, and double brackets, the apply family, for loops, and base plots, so readers can read wild caught R code.

Chapter 28, Quarto: documents that mix prose and code, YAML headers, code chunks and their options, figures, tables, caching, inline code, and the publish workflow.

Chapter 29, Quarto formats: the many output formats from one source, including PDF, Word, presentations, dashboards and interactivity with Shiny and htmlwidgets, websites, and books.

## 2. Per chapter load bearing specifics

### Preface to the second edition

New or changed versus the first edition, as the preface itself states it. The first part is renamed Whole game. The Visualize part gets more thorough coverage than the first edition, though the ggplot2 book remains the full reference. The Transform part gains new standalone chapters on numbers, logical vectors, and missing values, split out of what was previously part of the data transformation chapter. The Import part is new as a set: it goes beyond flat text files to spreadsheets, databases, big data with Arrow, rectangling hierarchical data, and web scraping. The Program part is rewritten top to bottom, and function writing now covers wrapping tidyverse functions and tidy evaluation. The modeling part is removed entirely; the preface says modeling never got enough room to do it justice and points readers to the tidymodels packages and Tidy Modeling with R by Kuhn and Silge. The Communicate part now features Quarto instead of R Markdown, and the book itself was written in Quarto. Mine Cetinkaya-Rundel joins as a co author. She and Wickham are colleagues at Posit, the company formerly known as RStudio.

### Introduction

The workflow model: import, tidy, then an iterative understand cycle of transform, visualize, and model, then communicate, with programming surrounding all of it. The quantitative claim the task asked about is present, verbatim in substance: there is a rough 80/20 rule at play, in that you can tackle about 80 percent of every project using the tools in this book, but you will need other tools for the remaining 20 percent. A second 80/20 style claim follows in the organization section: learning import and tidying first is suboptimal because 80 percent of the time it is routine and boring, and the other 20 percent of the time it is weird and frustrating, so the book starts with visualization and transformation instead. Prerequisites as printed: R 4.2.0 or later recommended, RStudio 2022.02.0 or later, and the tidyverse installed with one call, install.packages("tidyverse"). Loading the tidyverse loads nine core packages: dplyr, forcats, ggplot2, lubridate, purrr, readr, stringr, tibble, and tidyr. tidyverse_update() checks for package updates. The companion package list installed for datasets and one off examples includes arrow, babynames, curl, duckdb, gapminder, ggrepel, ggridges, ggthemes, hexbin, janitor, Lahman, leaflet, maps, nycflights13, openxlsx, palmerpenguins, repurrrsive, tidymodels, and writexl. Garrett Grolemund is Garrett in the prerequisites pointer to his book Hands On Programming with R, recommended for readers who have never programmed.

### Chapter 1, Data visualization

Package: ggplot2, inside the tidyverse. Dataset: penguins from palmerpenguins, 344 penguins with species, island, bill length and depth, flipper length, body mass, sex, and year. Core template: ggplot(data, aes mappings) plus geom layers joined with plus signs. Key functions: aes, geom_point, geom_smooth, geom_bar, geom_histogram, geom_density, geom_boxplot, geom_line, facet_wrap, labs, and ggsave for saving, with the note that ggsave defaults to the size of the current plot pane. Rules of thumb printed in the chapter: a categorical variable is best shown with bar charts and a numerical variable with histograms; a bar chart of a continuous variable is flagged as a common problem because binning is hidden; colorblind friendly palettes are recommended, with scale_color_colorblind from ggthemes used in examples. The chapter also teaches reading variable type abbreviations in glimpse output: int, dbl, chr, and dttm.

### Chapter 2, Workflow: basics

Assignment uses the arrow formed by a less than sign and a hyphen. Object names can contain letters, numbers, underscores, and periods, must start with a letter, and the book strongly recommends snake_case, lowercase letters, numbers, and underscores only. RStudio shortcut Alt plus hyphen inserts the assignment operator. Calling functions, argument matching, seq for sequences, and comments with the hash sign. The chapter stresses that R is case sensitive and that autocomplete and the history in RStudio are the working aids. No dataset beyond toy vectors.

### Chapter 3, Data transformation

Package: dplyr. Dataset: flights from nycflights13, all 336,776 flights that departed New York City in 2013, plus the related airlines, airports, planes, and weather tables used lightly here and fully in the joins chapter. Verbs are organized exactly as the summary states: rows with filter, arrange, distinct, and the slice family including slice_head, slice_min, and slice_max; columns with select, mutate, rename, and relocate; groups with group_by, summarize (also spelled summarise), and ungroup. Selection helpers include starts_with, ends_with, contains, matches, any_of, and all_of. The pipe section teaches the native pipe |> , new in base R 4.1, as the default, with a subsection on the older magrittr pipe %>% that readers will still meet in existing code, and RStudio can be set to insert the native pipe. The case study at the end is a real quantitative lesson: plotting sample size against a summary shows that the groups with the smallest sample sizes show the most variation, illustrated with batting averages from the Lahman package, where the best and worst averages concentrate among players with few at bats. The printed moral is that averages computed from small samples are unreliable, so always pair an aggregate with a count.

### Chapter 4, Workflow: code style

Content is the tidyverse style guide in condensed form. Load bearing rules: snake_case names, short but meaningful; spaces after commas and around operators, with infix operators surrounded by spaces except for the colon operators and exponentiation; one argument per line when a call runs long; pipes start each new line indented, with the pipe at the end of the line; ggplot2 layers follow the same one layer per line layout; sectioning comments use a trailing run of hyphens or equals signs so RStudio can fold and navigate them. The styler package can restyle code automatically and has an RStudio addin. Dataset reused: flights.

### Chapter 5, Data tidying

Package: tidyr. The three tidy data rules, printed verbatim in substance: each variable is a column, each observation is a row, and each value is a cell. Datasets used: the built in tidyr teaching tables table1 through table4b and who2 (the World Health Organization tuberculosis data), billboard (song rankings), and cms_patient_experience from a data.cms.gov download. Key functions: pivot_longer with cols, names_to, values_to, names_sep, names_pattern, and values_drop_na; pivot_wider with names_from and values_from; separate style parsing is now largely done inside pivoting with names_sep and names_pattern rather than the older separate function. Worked examples include computing a case rate per 10,000 population and household income and member counts in the cms data. The chapter frames tidying and transforming together as wrangling.

### Chapter 6, Workflow: scripts and projects

Practical specifics: never save your workspace on exit and never rely on setwd; instead use RStudio projects with relative paths, and the here package is the recommended way to build robust paths. The chapter recommends the RStudio option to not restore .RData on startup (usethis::use_blank_slate is mentioned in code), restarting R often with Shift plus Ctrl or Cmd plus F10, and running scripts with Ctrl plus Enter line by line or source for the whole file. Working directory functions getwd and the file pane are covered. Datasets: flights again for script examples, plus diamonds for a saved hex plot written with ggsave and write_csv.

### Chapter 7, Data import

Package: readr. Key functions: read_csv, read_tsv, read_delim, read_csv2 for semicolon files, read_fwf for fixed width, read_lines for raw lines, write_csv, write_rds and read_rds for Rs binary format, and problems() to inspect parse failures. Column type system: readr guesses from the first rows; guessing can be overridden with col_types using cols, col_double, col_character, col_factor, col_date and friends, or cols_only to read a subset. Printed specifics worth keeping: CSV files carry no type information, which is why guessing exists; factors and dates are the types guessing gets wrong most often in practice; read_csv on multiple files via list.files with full names and an id argument stacks them and records provenance in a new column; janitor::clean_names is recommended for standardizing messy column names; tribble builds data row by row for hand entry. A students.csv example carries the teaching points about NA strings, including that readr treats both empty strings and the literal NA as missing by default in character columns and that na argument controls this.

### Chapter 8, Workflow: getting help

Short chapter. The reprex package and reprex::reprex() are the load bearing tools: a reproducible example must be self contained, include the data or a dput of it, load its packages, and be runnable by pasting. set.seed style reproducibility and session info are part of the advice. Search strategy: Google with R bracketed terms, Stack Overflow, and package vignettes. No dataset.

### Chapter 9, Layers

The grammar of graphics chapter. Seven components are named in the layered grammar summary: data, aesthetic mappings, geometric objects, statistical transformations, scales, coordinate systems, and faceting, with position adjustments covered in their own section. Dataset: mpg (234 cars) throughout, plus diamonds and a New Zealand map example with nz maps data. Key functions and specifics: aes with alpha, shape, size, group, and the rule that an aesthetic set inside aes maps data while set outside aes it is a fixed property; geom_point, geom_smooth, geom_bar, geom_col, geom_histogram, geom_boxplot, geom_jitter, geom_count, geom_tile style geoms, and geom_density_ridges from ggridges; stat functions are usually hidden behind geoms, exposed via after_stat and stat_summary; position adjustments identity, jitter, dodge, stack, and fill; coordinate systems coord_flip, coord_fixed, coord_polar, and coord_quickmap for maps. Printed rule: geom_bar uses stat_count and geom_col uses stat_identity, so use col when heights are already in the data.

### Chapter 10, Exploratory data analysis

EDA is defined as an iterative cycle: generate questions, investigate with visualization, transformation, and models, then refine questions. Datasets: diamonds (about 54,000 diamonds) is the main one, plus faithful (Old Faithful eruptions) and flights for a cancelled flights investigation. Key techniques: histograms and frequency polygons with binwidth choice driving the finding; geom_freqpoly and cut_width and cut_number for covariation by binning a continuous variable; boxplots with fct_reorder for categorical by continuous; geom_count, geom_tile with count, geom_bin2d, and geom_hex (needs the hexbin package) for two continuous variables; coord_cartesian with xlim and ylim to zoom without dropping data, contrasted with scale limits which drop data and can silently change computations. The unusual values section teaches that outliers in diamonds cluster at impossible values such as zero or extreme width and depth entries, found by filtering sorted extremes. The patterns and models section is deliberately thin: it shows a model only to remove a strong pattern (a linear model of log price on log carat via tidymodels is sketched) and then defers modeling to other books. That deference is itself a load bearing fact about scope.

### Chapter 11, Communication

Packages: ggplot2 scales, ggrepel for non overlapping text, patchwork for combining plots, and scales for label formatting. Key functions: labs for title, subtitle, caption, axis, and legend labels; annotate with geom text and label; geom_text and geom_label_repel from ggrepel; scale_x_continuous and scale_y_continuous with breaks, labels, label_dollar, label_percent, and label_comma style formatters from scales; scale_color_brewer and viridis style discrete and continuous palettes are referenced; theme functions and theme elements such as element_text, plus legend position control through theme and guides; patchwork operators plus and slash for side by side and stacked layouts. Printed guidance: figure size and resolution are set in chunk options for reports (fig.width, fig.height, out.width and dpi discussion appears here and again in Quarto); the chapter stresses that titles should state the conclusion, captions should credit sources, and text size must be checked at final output size because ggplot2 sizes are absolute, not relative.

### Chapter 12, Logical vectors

Dataset: flights. Key content: comparisons produce logical vectors; near() from dplyr should be used instead of equals for floating point comparison because of binary rounding; Boolean operators and, or, not, and xor; the precedence trap that filter conditions joined by commas behave like and; summaries sum and mean over logicals count TRUE values, with any and all for existence checks; if_else with its true, false, and missing arguments and the strictness that both branches must have the same type, contrasted with base ifelse; case_when with formula style conditions and a .default argument, presented as the multi branch replacement for nested if_else; coalesce appears here in passing for filling missing values from another vector. Printed warning: if_else requires matching types, so a numeric branch and an NA branch need a typed NA such as NA_real_.

### Chapter 13, Numbers

Dataset: flights, plus a small sales tibble built in the text. Key functions: parse_number and parse_double from readr for extracting numbers from strings; count with wt and sort arguments, and n() inside summarize; rounding with round (which uses bankers rounding, rounding half to even, a printed and surprising specific), floor, ceiling, and the trick of rounding to a power of ten with a negative digits argument; cut for binning numbers into ranges; min_rank, dense_rank, row_number, and percent_rank for ranking, with the printed note that min_rank leaves gaps after ties the way competition ranking does; lead and lag for offsets, used to compute differences and to find flights patterns; cumsum, cummean, cummin, cummax style cumulative functions via base R and dplyr; summaries mean, median, sd, IQR, mad, quantile, min, max, first, last, and nth. The chapter also warns that mean is sensitive to outliers where median is not, and that the arithmetic on counts of flights per day is the running example for center and spread.

### Chapter 14, Strings

Package: stringr, built on stringi. Dataset: babynames for letter and name pattern work. Key functions: str_length, str_c for combining with sep and collapse, str_glue (and glue::glue) for interpolation with expressions inside braces, str_sub for extracting and replacing substrings by position, str_flatten, str_to_lower, str_to_upper, str_to_title, str_sort and str_order with locale, and str_equal. The tidyr extraction functions get major coverage: separate_wider_delim, separate_wider_position, separate_wider_regex, and the separate_longer family, presented as the modern replacements for the older separate function. Printed specifics: strings use double quotes by preference, single quotes are for quoting inside; escaping uses backslash; raw strings with r"(...)" syntax avoid escape doubling; R strings are Unicode and stringr handles non English text with locale aware functions, with stringi named as the engine underneath.

### Chapter 15, Regular expressions

Package: stringr, with the pattern engine being the ICU engine via stringi unless fixed() or coll() is used. Dataset: babynames again, plus the built in fruit, words, and sentences vectors from stringr. Key functions, organized in the chapter as a table worth keeping: str_view to inspect matches, str_detect for a logical, str_count for counts, str_subset and str_which for filtering, str_extract and str_extract_all, str_match for capture groups, str_replace and str_replace_all, str_remove and str_remove_all, str_split, and separate_wider_regex for column extraction. Pattern specifics printed: dot matches any character except newline, anchors caret and dollar sign, character classes and negated classes, escaping with double backslash in R strings, quantifiers question mark, plus, star, and braces for exact counts, alternation with the vertical bar, and grouping with parentheses and back references. Pattern control: regex() options for ignore_case, dotall, and multiline, fixed() for literal matching, and coll() for locale collation. Practice sections work through finding names with patterns and replacing text, and the closing section notes regex also appears in base R functions, list.files patterns, and other packages.

### Chapter 16, Factors

Package: forcats. Dataset: gss_cat from forcats, the General Social Survey extract with year, marital status, age, race, income (rincome), party identification, religion, and denomination, 21,483 rows as printed in the chapter exploration. Key functions: factor and fct for creation with explicit levels, readr col_factor for parsing factors on import, fct_infreq for ordering by frequency, fct_rev, fct_reorder for ordering one factor by a summary of another variable, fct_reorder2 for line plots, fct_relevel for manual moves, fct_recode for renaming levels, fct_collapse for grouping levels, fct_lump_n, fct_lump_prop, and fct_lump_lowfreq for pooling rare levels, and fct_count. Printed specifics: factors are integers under the hood with a levels attribute; the default level order is alphabetical, which is rarely the order you want in plots; ordered factors exist but the chapter advises they are rarely needed and can behave surprisingly in models. The running lesson is that bar charts of survey variables only read well after reordering levels by frequency or by a related summary.

### Chapter 17, Dates and times

Package: lubridate. Datasets: flights (with its year, month, day, hour, minute, and time_hour columns), plus a small lakers style example avoided in favor of in text tibbles and the how old is Hadley worked example. Types: date, date time (POSIXct), and time (hms, via the hms package). Key functions: today and now; ymd, mdy, dmy and the hms suffixed parsers such as ymd_hms; make_date and make_datetime; as_date and as_datetime for conversion, including the printed gotcha that converting a date time to a date drops time in the local zone; component getters and setters year, month (with label argument), mday, yday, wday, hour, minute, second, and update; floor_date, ceiling_date, and round_date for rounding to units; time span classes duration (exact seconds, ddays, dyears), period (human units, days, years as functions), and interval with %--% and int_length and division of intervals by durations to get ages; time zone handling with tz arguments, with_tz to change the display zone keeping the instant, and force_tz to change the instant keeping the clock reading. Printed specifics: lubridate reports the flights times are recorded in the America/New_York zone in the source data construction; a duration year is exactly 365 days in seconds terms while a period year follows the calendar, which is why age calculations use interval divided by years(1) as a period.

### Chapter 18, Missing values

Short, dense chapter. Core specifics: NA propagates through arithmetic and comparisons, and comparisons with NA return NA, so filtering needs is.na checks or the chapter shows dplyr filter keeps only TRUE rows and silently drops NA results; is.na, is.nan, and the distinction that NaN is produced by operations such as zero divided by zero and behaves like a missing value for most purposes; na_if to convert sentinel values to NA, and coalesce to replace NA with a fallback, including coalesce across several vectors; explicit missing values are present in the data while implicit ones are absent rows, and tidyr complete, expand style crossing, and fill (fill down by default, with .direction downup options in the package) convert between them; pivot_wider creates implicit missing values that values_fill can address; factors can keep empty groups in grouped summaries and plots with .drop equals FALSE and drop equals FALSE arguments. Dataset: flights for cancelled flight missingness, a small health style tribble built in text, and the who style stock example avoided in favor of a prices tibble built in the chapter.

### Chapter 19, Joins

Package: dplyr join family. Datasets: the full nycflights13 relational set, flights2 derived in chapter, planes, airlines, airports, and weather, plus babynames for a second relational example and small x and y teaching tibbles. Key specifics, all load bearing for data engineering: a primary key uniquely identifies each observation and a foreign key links to another tables primary key; the chapter teaches verifying keys with count plus a filter for counts above one, and finding rows without matches with anti_join; surrogate keys such as a row number are warned against as a replacement for natural keys when tables must be joined later. Mutating joins: inner_join, left_join, right_join, full_join, with left the workhorse. Filtering joins: semi_join and anti_join. Key specification: join_by is the modern interface, replacing the older by character vector, and supports different names on each side with equals syntax inside join_by; natural joins on all shared columns are flagged as dangerous, with the flights and planes year collision as the printed example, where year means flight year in one table and build year in the other, producing suffixes year.x and year.y and many failed matches. New in this edition and in current dplyr: non equi joins with inequality conditions, closest() for rolling joins (join to the nearest value, used for matching each flight to the closest weather observation style problems), and overlap joins with between, within, and overlaps helpers. Join diagnostics: unmatched argument options in newer dplyr and relationship arguments such as many to many checks are part of the current tooling the chapter demonstrates in code.

### Chapter 20, Spreadsheets

Packages: readxl and writexl for Excel, googlesheets4 for Google Sheets. Key functions: read_excel with sheet, range, col_types, and na arguments, excel_sheets to list sheets, readxl_example for bundled files, write_xlsx from writexl, read_sheet and gs4_example and sheet_names and gs4_deauth for public sheets, and write_sheet. Printed specifics that matter in practice: spreadsheets store formatting as data, so merged cells, multiple header rows, footnotes below tables, and values encoded by cell color all break naive import, and the chapter works through a bake sale sheet, a students roster with merged and colored cells, and a deaths sheet (James Bond actor deaths, used to show reading a specific cell range) to show range based reading as the fix; Excel dates and mixed type columns force col_types to text followed by manual parsing with parse_number and as.numeric coercion warnings shown; Google Sheets reading defaults to authentication, and gs4_deauth allows public sheet access without credentials. The chapter is explicit that if data will be reused, export to CSV rather than treating the spreadsheet as the database.

### Chapter 21, Databases

Packages: DBI for the interface, dbplyr for translation, duckdb as the in process teaching database, with RPostgres and RMariaDB named as the server drivers. Key functions and workflow: DBI::dbConnect with a driver object, dbListTables, tbl() to create a lazy table, dplyr verbs on the lazy table which generate SQL without running it, show_query() to see the generated SQL, collect() to pull results into memory, compute() to materialize inside the database, dbWriteTable and copy_to for getting local data in, and dbGetQuery and dbExecute style raw SQL through DBI, with sql() and glue style interpolation cautions. Printed specifics: dbplyr translates filter, mutate, group_by, summarize, arrange, select, rename, joins, and distinct, but window and aggregation translations differ by backend and some R functions have no SQL equivalent, with the function translation section cataloguing which arithmetic, string, date, and conditional functions translate and noting that median and other quantiles often do not translate directly on some backends; lazy evaluation means a pipeline can be built and inspected before any data moves; DuckDB can query CSV and parquet and register Arrow data, bridging to the next chapter. Dataset: a duckdb copy of flights and planes built in the chapter.

### Chapter 22, Arrow

Packages: arrow, with duckdb and dbplyr for the hand off. Dataset: Seattle Public Library checkouts by title, 41,389,465 rows from April 2005 to October 2022, a 9 GB CSV as printed. Load bearing specifics, several quantitative: a good rule of thumb printed in the chapter is that you usually want at least twice as much memory as the size of your data, and many laptops top out at 16 GB, so a 9 GB file should not be read with read_csv; open_dataset scans only a few thousand rows to infer structure and then reads on demand, and the chapter notes the ISBN column is blank for the first 80,000 rows, forcing an explicit schema override with schema(ISBN equals string()); the same grouped count query took about 10 seconds on the CSV on Hadleys computer and runs far faster after conversion; parquet advantages as printed are smaller size through encodings and compression, a rich type system, columnar storage so only needed columns are read, and metadata; write_dataset partitions data into a directory of parquet files by a grouping variable such as CheckoutYear and CheckoutMonth style keys, and partitioned datasets let queries skip whole files; to_duckdb hands an Arrow dataset to DuckDB so SQL or dbplyr can be used, and the chapter frames arrow versus dbplyr as two dplyr backends, chosen by where the data already lives. curl::multi_download is recommended for very large downloads because it shows progress and can resume.

### Chapter 23, Hierarchical data

Packages: tidyr rectangling verbs, jsonlite for JSON, repurrrsive for teaching data. Datasets: gh_users and gh_repos (GitHub users and repositories as nested lists) and got_chars (Game of Thrones characters) from repurrrsive, plus JSON files read with read_json. Key functions: list columns in tibbles, str to inspect structure, unnest_longer to put each element in its own row, unnest_wider to put each named element in its own column, unnest_auto, hoist for targeted extraction, names handling with names_sep, and where plus list type checks for finding list columns. Case studies: GitHub data, a repos JSON, and a characters dataset where nested vectors of aliases and allegiances must be lengthened before analysis. Printed specifics: JSON types map to R types imperfectly, with null becoming NULL and dropping elements, which jsonlite handles by simplifying where it can; the chapter teaches inspecting with str at a limited depth before unnesting, because blind unnesting on deep data produces thousands of columns.

### Chapter 24, Web scraping

Package: rvest. Key functions: read_html, minimal_html for teaching, html_elements and html_element with CSS selectors, html_text2 for visible text, html_attr and html_attrs, html_table for tables, and session and form functions are mentioned only briefly. Selector specifics: element names, class selectors with a leading period, id selectors with a hash, descendant and child combinators, and the SelectorGadget browser tool is recommended for finding selectors visually. Ethics and legality section specifics as printed: check robots.txt expectations and site terms, identify yourself, rate limit requests (the chapter suggests being polite and slow, and the polite package is named as an option in the wider ecosystem discussion), and never scrape data you do not have the right to use; dynamic sites rendered with JavaScript cannot be scraped with rvest alone and the chapter points to browser automation tools (chromote and the older RSelenium lineage) as the next step rather than teaching them. Worked examples scrape a simple teaching page and a books style demo table and a Lego movie style table from the rvest site, plus an IMDb style chart is avoided in favor of bundled examples; the Star Wars films table on the rvest reference site is the main full example.

### Chapter 25, Functions

Content: when you copy and paste code a third time, write a function (the chapter states the rule of thumb that duplication beyond two copies is the trigger, in substance). Vector functions: default arguments, argument checking with stopifnot style checks and rlang::abort in examples, return values with invisible returns for side effect functions, and the dot dot dot argument for passing extra arguments onward. Data frame functions are the editions big addition: tidy evaluation with embracing, written as double curly braces around an argument name, lets a function take unquoted column names for dplyr verbs and ggplot2 aesthetics; pick() is taught for selecting columns inside functions, and across() for applying verbs to sets of columns; the chapter also covers the data pronoun .data for avoiding global variable notes in package checks. Plot functions wrap ggplot2 the same way, with aes embracing. Style section: function names should be verbs, arguments nouns, and long functions should be split; snake_case applies to functions too. Datasets: flights and diamonds in examples, with grouped_mean style wrappers as the canonical example.

### Chapter 26, Iteration

Packages: purrr, plus dplyr across. Key specifics: across() with .cols using selection helpers and where(is.numeric) style predicates, .fns as a single function, a list of functions, or a lambda, and .names templates with .col and .fn placeholders; if_any and if_all for row filtering across columns; map family map, map_chr, map_dbl, map_int, map_lgl, map_df style list_rbind, walk and walk2 and pwalk for side effects such as writing files, map2 for two inputs, and the tilde lambda shorthand with .x; reading many files by listing paths, reading with one map call, and combining with list_rbind with an id column for provenance, shown against the databases and spreadsheets chapters patterns with readxl across many Excel files in a data directory; saving multiple outputs by splitting a data frame by group and walking over names and data to write one CSV per group; safely and possibly style error handling are introduced through possibly for wrapping a failing reader. Printed warning: for loops are not slow in R per se, the apply chapter companion makes the same point, but iteration functions win on clarity; copying objects inside loops is the real performance trap the chapter names.

### Chapter 27, A field guide to base R

Key specifics: bracket subsetting for vectors, lists, and data frames, including the difference between subsetting a data frame by rows and columns with commas versus treating it as a list; dollar sign extracts one column and does partial matching, which the chapter flags as a reason to prefer double brackets in programs because double brackets are exact and work with a variable holding the name; drop equals FALSE to keep a data frame when selecting one column with brackets; the apply family apply, lapply, sapply, vapply (vapply is the safe one because it requires a template for the output type), tapply, and mapply in brief; for loops with seq_along for safe indexing; base plots plot, hist, and boxplot named as quick checks. The chapter purpose is reading other peoples code, not replacing tidyverse habits, and it says so in substance.

### Chapter 28, Quarto

Key specifics: a .qmd file has a YAML header, prose in markdown, and code chunks fenced with three backticks and the language in braces; chunk options now use the hash pipe comment style inside chunks, including label, echo, eval, include, warning, message, fig.width, fig.height, fig.cap, fig.alt, and cache; labels are required in practice because they name figures for cross references with the at sign syntax; inline code embeds computed values in prose so numbers in text cannot drift from the data; the visual editor and source editor are both supported in RStudio; tables via knitr::kable and the gt package for polished tables; caching with cache true speeds re renders but the chapter warns stale caches hide data changes, so dependson style care is needed; quarto::quarto_render renders programmatically; the workflow section covers rendering to HTML by default, the Preview button, and publishing options including Quarto Pub, GitHub Pages style hosting, and Posit Connect in the wider discussion. The chapter replaces the first editions R Markdown chapter wholesale.

### Chapter 29, Quarto formats

Key specifics: output format is set permanently in YAML or transiently with quarto_render and an output_format argument, which can take a list to build several formats at once; document formats include HTML, PDF (via LaTeX or Typst engines as available), Word docx, and OpenDocument; presentation formats include revealjs HTML slides, PowerPoint, and Beamer; interactivity comes in two kinds, Shiny documents with a server, and client side htmlwidgets such as leaflet maps and DT tables, with the printed note that Quarto inserts a static screenshot of a widget when rendering to a static format like PDF in a book; dashboards are covered as a format option in the current Quarto line; websites and books are multi file projects driven by a _quarto.yml configuration file; other formats listed include journals templates, email, and the Julia and Python execution engines are acknowledged since Quarto is language agnostic, though the book only uses R through knitr.

## 3. What the book does not cover

Modeling in any depth. The first editions modeling part was removed. Apart from one EDA section that fits a simple model to remove a pattern and immediately moves on, there is no regression teaching, no classification, no resampling, no tuning, and no model evaluation. Readers are sent to Tidy Modeling with R and the tidymodels packages, which are named but not taught; tidymodels appears in the install list and in a passing EDA example only.

Statistical inference. There is no hypothesis testing framework, no confidence interval theory, no p value discussion as a method, no sampling distribution teaching, and no experimental design. The EDA chapter talks about variation and patterns qualitatively. Anyone needing inference must go elsewhere, for example to an inference focused text.

Machine learning beyond the modeling pointer. No trees, no ensembles, no neural networks, no feature engineering, no cross validation. Same referral as modeling.

Big data at real scale. The introduction is explicit: the book proudly and primarily focuses on small, in memory datasets, the tools handle hundreds of megabytes easily and a few gigabytes with care, and readers routinely working with 10 to 100 GB are sent to data.table, which is not taught. The database and Arrow chapters teach subsetting and lazy computation against larger stores, but there is no distributed computing, no Spark, no cluster work, and no streaming data.

Other languages. Python and Julia are explicitly excluded, with the stated reason that it is best to master one tool at a time. Multilingual workflows, reticulate, and cross language pipelines are absent.

Shiny and interactive application building. Shiny appears only as a Quarto output option. There is no reactivity teaching, no app architecture, no deployment practice.

Package development. Functions are taught for analysis scripts. There is no package structure, no R CMD check, no testing framework teaching such as testthat, no documentation system such as roxygen2, and no CRAN submission material.

Production engineering around R. No version control teaching (Git is assumed or ignored rather than taught), no environments or dependency management such as renv, no Docker, no CI, no scheduling or orchestration of R jobs, no APIs built with plumber, and no performance profiling beyond scattered warnings about copying in loops and the Arrow and database chapters on lazy evaluation.

Advanced graphics beyond ggplot2. No base graphics depth beyond a field guide section, no lattice, no three dimensional or network visualization teaching, and mapping stops at coord_quickmap examples and a leaflet widget cameo in the formats chapter.

Text and other unstructured data at depth. Strings and regex get two solid chapters, but there is no natural language processing, no tokenization framework, no text modeling. Images, audio, and spatial data have no chapters; spatial appears only as map coordinate systems and one New Zealand example dataset.

Causal inference, Bayesian methods, time series forecasting, and survival analysis. None are covered. Dates and times are taught as data wrangling, not as time series analysis; there is no autocorrelation, no seasonality decomposition, and no forecasting.

Data collection design. No survey design, no sampling methods, no web APIs as a first class topic: APIs are mentioned as an import source in the introduction and JSON handling implies them, but there is no httr2 chapter, no authentication, pagination, or rate limit engineering for APIs. Web scraping covers static HTML only, with dynamic sites deferred to tools the book does not teach.

Reproducibility beyond documents. Quarto covers literate reporting well, but data versioning, pipeline tools such as targets, and project level dependency pinning are not taught.

## Synthesis: what GSE takes from this book

### The tidy contract as ingestion schema discipline (IMPLEMENTATION)

Chapter 5's tidy data contract (each variable a column, each observation a row, each value a cell) is the schema the sweep ingestion and book extraction masters already approximate informally. IMPLEMENTATION: every GSE tabular artifact declares its grain in its header (one row per what), and any artifact that cannot state its grain in one sentence is not tidy and does not merge. The printed cautionary case in Chapter 3 (aggregates from small groups vary the most, so always pair a summary with a count) is already GSE doctrine in the signal families (minimum support, Wiring Amendment item N) and this book is its textbook citation.

### One grammar, three backends, is the data layer's shape (TRANSFER)

Chapters 21 and 22 are the architectural payload: dbplyr runs the same dplyr verbs as lazy SQL against a database (tbl, show_query, collect), and arrow runs the same verbs over parquet datasets without loading them into memory, with the printed rule of thumb to keep at least twice as much RAM as the data size and the worked example of 41,389,465 rows in 9 GB of CSV (Seattle library checkouts) that should never pass through read_csv. IMPLEMENTATION: GSE's masters (940,102 equation rows, 102,082 situational rows, the sweep corpus) belong in partitioned parquet with dataset level filtering, not in flat JSONL scans, and any analysis code written against the small form should run unchanged against the partitioned form. That is the difference between the extraction masters being a library and being a pile.

### Join discipline is where silent corruption lives (IMPLEMENTATION)

Chapter 19's rules (verify a claimed primary key actually identifies rows uniquely with count plus a check for n greater than 1, find orphans with anti_join, always specify keys explicitly with join_by, and the printed cautionary collision in which flights and planes both carry a year column meaning different things) map one to one onto GSE's known failure modes: roster identity joins across seasons, the double landed sweep record, and name variant merging. IMPLEMENTATION: every production join in the ingestion layer ships with its key uniqueness check and its anti_join orphan count in the run log; a join without both numbers in the log is treated as unverified, the same standard as a dossier without a spot check.

### The honest boundary: this book deliberately does not teach modeling (TRANSFER)

The 2nd edition removed the modeling part entirely and refers readers to Tidy Modeling with R; it teaches no inference, no resampling, no tidymodels, and it is explicitly a small in memory book (hundreds of megabytes easily, a few gigabytes with care, 10 to 100 GB referred out to data.table, which it does not teach). It also omits Git, renv, testing, package development, Shiny, APIs and pipeline tooling. TRANSFER: adopting R4DS as the data manipulation standard settles the wrangling layer only. GSE's modeling standard remains ISLR plus CASI plus Tidy Modeling with R (unacquired, a candidate addition to the needed list), and its scale standard remains the Arrow and parquet path above plus the data engineering shelf (Kleppmann, Reis and Housley) still on the needed list.

## Honest scope note

Read entire from the authors' Quarto source files, which are the book's full text including code; figure images themselves are not in the source text, so visual examples are known from their captions, code and surrounding prose rather than from rendered plots. The supplied poster link is dossiered above for what it is and contributed nothing to the extraction. All specifics are as printed in the source; no number in this dossier comes from the poster.
