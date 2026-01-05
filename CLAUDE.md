# CLAUDE.md - AI Assistant Guide for nflverse-data

**Last Updated:** 2026-01-05
**Repository:** nflverse/nflverse-data
**Purpose:** Automated data releases for nflverse projects

---

## Table of Contents

1. [Repository Overview](#repository-overview)
2. [Project Structure](#project-structure)
3. [Key Technologies & Dependencies](#key-technologies--dependencies)
4. [Development Workflows](#development-workflows)
5. [R Package Development](#r-package-development)
6. [GitHub Actions Automation](#github-actions-automation)
7. [Data Management & Release Process](#data-management--release-process)
8. [Betting Analytics Module](#betting-analytics-module)
9. [Code Conventions & Style](#code-conventions--style)
10. [Common Tasks](#common-tasks)
11. [Testing & Quality Assurance](#testing--quality-assurance)

---

## Repository Overview

### Purpose
This repository serves as the central data storage and distribution hub for the nflverse ecosystem. It hosts automated data releases scraped and processed via GitHub Actions workflows.

### Key Functions
- **Data Storage**: Hosts NFL data releases in multiple formats (RDS, CSV, Parquet, QS, CSV.GZ)
- **Automated Updates**: Scheduled workflows update data from various NFL sources
- **Distribution**: Data is consumed by the `{nflreadr}` R package
- **Archival**: Historical data is archived to `nflverse-data-archives` repository
- **Analytics**: Includes a comprehensive betting analytics Python stack

### Primary Users
- R package maintainers in the nflverse ecosystem
- Data analysts using `{nflreadr}` package
- Sports betting analysts using the betting_analytics module
- GitHub Actions workflows from related repositories

---

## Project Structure

```
nflverse-data/
├── R/                          # R package source code
│   ├── archive.R               # Archival functions
│   ├── gh_cli.R                # GitHub CLI wrapper functions
│   ├── upload.R                # Upload and save functions
│   └── zzz.R                   # Package initialization
├── man/                        # R documentation (auto-generated)
│   └── data_releases.rds       # Cached release information
├── dev/                        # Development scripts
│   ├── run_archive.R           # Archive execution script
│   ├── run_s3_archive.R        # S3 archival script
│   └── reupload_assets.R       # Re-upload utility
├── .github/workflows/          # GitHub Actions workflows
│   ├── run_archive.yaml        # Archive automation
│   ├── run_s3_archive.yaml     # S3 archive automation
│   ├── heartbeat.yml           # Keep GHA alive
│   └── test.yaml               # Testing workflow
├── betting_analytics/          # Python betting analytics stack
│   ├── api/                    # Odds API integration
│   ├── calculators/            # Core calculation engines
│   ├── models/                 # Advanced models (correlation, parlay)
│   ├── utils/                  # Utilities (live monitor)
│   ├── config/                 # Configuration files
│   ├── examples/               # Usage examples
│   ├── data/                   # Data storage
│   ├── tests/                  # Unit tests
│   └── main.py                 # Main entry point
├── DESCRIPTION                 # R package metadata
├── NAMESPACE                   # R package exports
├── README.Rmd                  # Source for README.md
├── README.md                   # Main documentation
└── LICENSE.md                  # CC BY 4.0 license
```

---

## Key Technologies & Dependencies

### R Environment
- **R Version**: >= 4.4.0 (strict requirement)
- **Package Type**: Standard R package with Roxygen2 documentation
- **License**: CC BY 4.0

### Core R Dependencies

#### Data Processing
- `arrow` (>= 5.0.0) - Parquet file handling
- `data.table` (>= 1.14.0) - High-performance data manipulation
- `qs` (>= 0.25.1) - Fast serialization format

#### GitHub Integration
- `gh` (>= 1.3.0) - GitHub API wrapper
- `piggyback` (>= 0.1.4) - GitHub release asset management
- `httr` (>= 1.4.0) - HTTP requests

#### Utilities
- `cli` (>= 3.2.0) - Command-line interface
- `glue` (>= 1.5.0) - String interpolation
- `jsonlite` (>= 1.7.0) - JSON parsing
- `logger` - Logging
- `memoise` - Memoization/caching
- `purrr` (>= 0.3.4) - Functional programming
- `rlang` - R language features
- `fs` - File system operations

#### NFLverse Ecosystem
- `nflreadr` (>= 1.3.0) - NFL data reading (consumer of this repo's data)

### Python Environment (betting_analytics/)
- **Python Version**: >= 3.8
- **Key Dependencies**:
  - API integration libraries
  - NumPy/Pandas for data processing
  - Statistical libraries for calculations
  - YAML for configuration

### External Tools
- **GitHub CLI** (`gh`): Required for release management
  - Installation: https://github.com/cli/cli#installation
  - Used by `gh_cli.R` functions
  - Must be available on PATH

---

## Development Workflows

### Local Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/nflverse/nflverse-data.git
   cd nflverse-data
   ```

2. **Set up R environment**
   ```r
   # Install package dependencies
   install.packages("devtools")
   devtools::install_deps()

   # Load package for development
   devtools::load_all()
   ```

3. **Set up environment variables**
   - Copy `.Renviron-example` to `.Renviron`
   - Add required tokens:
     ```
     GITHUB_PAT=your_github_token
     GH_TOKEN=your_github_token
     ```

4. **Install GitHub CLI** (if not already installed)
   - macOS: `brew install gh`
   - Linux: See https://github.com/cli/cli#installation
   - Windows: See GitHub CLI documentation

### Documentation Workflow

#### README Updates
- **IMPORTANT**: Edit `README.Rmd`, NOT `README.md`
- README.md is auto-generated from README.Rmd
- Regenerate README.md:
  ```r
  rmarkdown::render("README.Rmd")
  ```

#### Function Documentation
- Uses Roxygen2 for documentation
- Document functions with Roxygen comments in source files
- Regenerate documentation:
  ```r
  devtools::document()
  ```
- Updates `man/` directory and `NAMESPACE` file automatically

### Git Workflow

1. **Branch Naming Convention**
   - Feature branches: `claude/feature-name-sessionid`
   - All Claude-created branches must start with `claude/`
   - Session ID appended at end for traceability

2. **Commit Message Style**
   - Concise, descriptive commit messages
   - Focus on "why" rather than "what"
   - Use heredoc format for multi-line messages:
     ```bash
     git commit -m "$(cat <<'EOF'
     Add feature description

     Additional context if needed
     EOF
     )"
     ```

3. **Push Strategy**
   - Always use: `git push -u origin <branch-name>`
   - Retry on network failures (up to 4 times with exponential backoff: 2s, 4s, 8s, 16s)

---

## R Package Development

### Package Structure

This is a standard R package following Hadley Wickham's R Packages conventions:

- **DESCRIPTION**: Package metadata, dependencies, authors
- **NAMESPACE**: Auto-generated; DO NOT edit manually
- **R/**: All R source code
- **man/**: Auto-generated documentation; DO NOT edit manually
- **dev/**: Scripts for development/maintenance (not in package)

### Key Exported Functions

#### Upload Functions (`R/upload.R`)

**`nflverse_upload(files, tag, repo, overwrite)`**
- Uploads files to a GitHub release
- Automatically creates timestamp files
- Wraps `gh_cli_release_upload()`
- Files: vector of file paths
- Tag: release name/tag
- Repo: defaults to "nflverse/nflverse-data"

**`nflverse_save(data_frame, file_name, nflverse_type, release_tag, file_types, repo)`**
- High-level function for saving and uploading data
- Converts data to multiple formats automatically
- Adds nflverse metadata attributes
- File types: `"rds"`, `"csv"`, `"parquet"`, `"qs"`, `"csv.gz"`
- Automatically ensures `season` and `week` columns are integers
- Adds `nflverse_type` and `nflverse_timestamp` attributes

#### Archive Functions (`R/archive.R`)

**`nflverse_archive(release_name, archive_tag, file_type, repo)`**
- Archives a release to nflverse-data-archives
- Downloads assets from source release
- Uploads to archive repository
- Cleans up temporary files
- Default file_type: ".rds"

**`.nflverse_download_assets(release_tag, file_type, download_dir, repo)`**
- Downloads assets from a GitHub release
- Uses curl multi_download for efficiency
- Returns paths to downloaded files

#### GitHub CLI Functions (`R/gh_cli.R`)

**`gh_cli_available()`**
- Validates GitHub CLI is installed
- Throws error with installation instructions if not available
- Called by all gh_cli_* functions

**`gh_cli_release_upload(files, tag, repo, overwrite)`**
- Low-level upload using `gh release upload` command
- Validates file paths before upload
- Uses `--clobber` flag for overwrite
- Comprehensive logging

**`gh_cli_release_tags(repo)`**
- Lists all release tags in a repository
- Returns character vector of tag names

**`gh_cli_release_assets(tag, repo)`**
- Queries assets for a specific release
- Returns data frame with name, size, downloads, last_update, url
- Excludes timestamp files from results

**`gh_cli_rate_limits(verbose)`**
- Checks GitHub API rate limit status
- Shows remaining requests, reset time
- Useful for monitoring automation

### Metadata Conventions

When saving data with `nflverse_save()`, data frames receive these attributes:

```r
attr(data_frame, "nflverse_type") <- nflverse_type
attr(data_frame, "nflverse_timestamp") <- format(Sys.time(),
    tz = nflreadr::nflverse_data_timezone,
    usetz = TRUE)
```

**Important**: Always use `nflreadr::nflverse_data_timezone` for consistency across the ecosystem.

### Column Type Enforcement

```r
# season and week are ALWAYS integers
if ("season" %in% names(data_frame)) data_frame$season <- as.integer(data_frame$season)
if ("week" %in% names(data_frame)) data_frame$week <- as.integer(data_frame$week)
```

This ensures consistency across all nflverse data releases.

---

## GitHub Actions Automation

### Active Workflows

#### 1. Archive Workflow (`run_archive.yaml`)

**Purpose**: Archives nflverse data releases to long-term storage

**Schedule**:
- Thursdays at 15:15 UTC during Sep-Jan (football season)
- 15th of each month at 15:15 UTC during Feb-Aug (off-season)
- Manual trigger via `workflow_dispatch`

**Process**:
1. Creates archive release tag: `archive-YYYY-MM-DD`
2. Queries all existing release tags
3. Matrix job: archives each release
4. Downloads .rds files from source release
5. Uploads to `nflverse/nflverse-data-archives`

**Environment Variables**:
- `NFLVERSE_ARCHIVE_TAG`: Source release tag (from matrix)
- `NFLVERSE_ARCHIVE_TO`: Destination archive tag
- `GITHUB_PAT` / `GH_TOKEN`: Authentication
- `R_KEEP_PKG_SOURCE`: Preserve package source

**Script**: Executes `dev/run_archive.R`

#### 2. S3 Archive Workflow (`run_s3_archive.yaml`)

**Purpose**: Uploads archives to S3 storage (alternative/backup)

**Script**: Executes `dev/run_s3_archive.R`

#### 3. Heartbeat Workflow (`heartbeat.yml`)

**Purpose**: Prevents GitHub from disabling workflows due to inactivity

**Schedule**: Monthly on the 1st at 02:00 UTC (`0 2 1 * *`)

**Process**:
1. Updates `.heartbeat` file with current date
2. Commits: "Keep GHA alive [date]"
3. Pushes to repository

**Why**: GitHub disables scheduled workflows after 60 days of repository inactivity

#### 4. Test Workflow (`test.yaml`)

**Purpose**: Runs package tests and checks

**Trigger**: Pull requests, pushes

### Workflow Conventions

- **Secrets**: Use `NFLVERSE_GH_TOKEN` for releases (higher permissions)
- **R Setup**: Always use `r-lib/actions/setup-r@v2`
- **Caching**: Version dependencies cache (`cache-version: 1`)
- **Dependencies**: Install from RSPM for speed, with local package
  ```yaml
  extra-packages: |
    local::.
    ropensci/piggyback
    nflverse/nflreadr
  ```

### Adding New Automation

When adding new scheduled data updates:

1. Create workflow in related data source repository (e.g., nflverse-pbp)
2. That workflow should:
   - Process/scrape data
   - Use `nflverse_save()` to upload to this repository
   - Target appropriate release tag
3. Update `README.Rmd` automation status table
4. Regenerate README

---

## Data Management & Release Process

### Release Organization

Releases are organized by data type/function, corresponding to `nflreadr` functions:

- `pbp` - Play-by-play data
- `player_stats` - Player statistics
- `rosters` - Team rosters
- `players` - Player information
- `snap_counts` - Snap count data
- `draft_picks` - Draft pick history
- `pfr_advstats` - Pro Football Reference advanced stats
- `nextgen_stats` - Next Gen Stats
- `injuries` - Injury reports
- `depth_charts` - Depth chart data
- `combine` - NFL Combine results
- `nfl4th` - Fourth down model data
- ... and more

### File Format Strategy

Data is released in multiple formats for different use cases:

| Format | Extension | Use Case | Library |
|--------|-----------|----------|---------|
| RDS | `.rds` | R native, preserves attributes | base R |
| CSV | `.csv` | Universal, human-readable | data.table |
| Parquet | `.parquet` | Columnar, efficient for analytics | arrow |
| QS | `.qs` | Fast R serialization | qs |
| CSV.GZ | `.csv.gz` | Compressed CSV | data.table |

**Default**: All formats unless specified otherwise

### Timestamp Management

Every release includes timestamp metadata:

**Files**:
- `timestamp.txt` - Human-readable update time
- `timestamp.json` - Machine-readable JSON with `last_updated` field

**Format**: Uses `nflreadr::nflverse_data_timezone` for consistency

**Timing**: Timestamp created BEFORE upload begins (not after), so it's only published if upload succeeds

### Upload Process

**Standard workflow for data producers**:

```r
# Process your data
my_data <- process_nfl_data()

# Save and upload in one step
nflverse_save(
  data_frame = my_data,
  file_name = "player_stats",
  nflverse_type = "player stats",
  release_tag = "player_stats",
  file_types = c("rds", "csv", "parquet", "qs", "csv.gz"),
  repo = "nflverse/nflverse-data"
)
```

**Custom upload workflow**:

```r
# Save files locally first
saveRDS(my_data, "my_file.rds")
data.table::fwrite(my_data, "my_file.csv")

# Upload files
nflverse_upload(
  files = c("my_file.rds", "my_file.csv"),
  tag = "my_release",
  repo = "nflverse/nflverse-data"
)
```

### Archive Strategy

- **Source**: nflverse/nflverse-data (active releases)
- **Archive**: nflverse/nflverse-data-archives (long-term storage)
- **Format**: Primarily .rds files (R-optimized)
- **Frequency**: Weekly during season, monthly during off-season
- **Retention**: All historical data preserved in archives

---

## Betting Analytics Module

### Overview

The `betting_analytics/` directory contains a standalone Python application for sports betting analysis. This is separate from the R package but lives in the same repository.

### Architecture

```
betting_analytics/
├── api/                    # Odds API integration
│   └── odds_api_client.py
├── calculators/            # Core calculation engines
│   ├── ev_calculator.py    # Expected value calculations
│   └── hedge_calculator.py # Hedge/arbitrage calculations
├── models/                 # Advanced models
│   ├── correlation_analyzer.py  # Correlation analysis
│   └── parlay_builder.py        # Parlay optimization
├── utils/                  # Utilities
│   └── live_monitor.py     # Real-time monitoring
├── config/                 # Configuration
│   └── config.yaml         # Main configuration
├── examples/               # Usage examples
│   ├── example_ev_scanner.py
│   ├── example_parlay_builder.py
│   ├── example_hedge_calculator.py
│   └── example_live_monitor.py
├── data/                   # Data storage
├── tests/                  # Unit tests
├── __init__.py            # Package initialization
├── main.py                # Main entry point
├── requirements.txt       # Python dependencies
├── setup.py               # Package setup
├── README.md              # Module documentation
├── FEATURES.md            # Feature documentation
└── QUICKSTART.md          # Quick start guide
```

### Key Features

1. **+EV Calculator**: Identifies positive expected value betting opportunities
2. **Correlation Analyzer**: Analyzes correlations for Same Game Parlays
3. **Parlay Builder**: Optimizes parlay construction
4. **Hedge Calculator**: Calculates hedging strategies
5. **Live Monitor**: Real-time odds monitoring and alerts
6. **The Odds API Integration**: Fetches odds from 40+ sportsbooks

### Configuration

**File**: `betting_analytics/config/config.yaml`

**Key Settings**:
- `odds_api.api_key`: The Odds API key (required)
- `ev_calculation.min_edge_percentage`: Minimum edge threshold
- `ev_calculation.sharp_books`: Sharp sportsbooks for true odds
- `parlay_builder.max_legs`: Maximum parlay legs
- `monitoring.live_odds_refresh`: Refresh interval in seconds

### Development Setup

```bash
cd betting_analytics
pip install -r requirements.txt

# Edit config/config.yaml with API key
# Run examples
python examples/example_ev_scanner.py
```

### Integration with R Package

- **Separate**: Python module is independent of R package
- **Data Sharing**: Could potentially consume nflverse data for analysis
- **Not Exported**: R package does not expose Python functions
- **Documentation**: Maintained separately in betting_analytics/

### Documentation Files

- **README.md**: Comprehensive guide, installation, usage
- **FEATURES.md**: Detailed feature descriptions
- **QUICKSTART.md**: Quick start tutorial

---

## Code Conventions & Style

### R Code Style

**Follow tidyverse/nflverse conventions**:

1. **Function Names**: `snake_case`
   ```r
   nflverse_upload()  # Good
   nflverseUpload()   # Bad
   ```

2. **Variable Names**: `snake_case`
   ```r
   release_tag <- "pbp"  # Good
   releaseTag <- "pbp"   # Bad
   ```

3. **Assignment**: Use `<-` not `=`
   ```r
   x <- 5  # Good
   x = 5   # Avoid
   ```

4. **Pipe**: Use native pipe `|>` (R >= 4.1)
   ```r
   data |> filter() |> select()  # Good
   data %>% filter() %>% select()  # Acceptable but |> preferred
   ```

5. **String Interpolation**: Use `glue` package
   ```r
   glue::glue("Uploading to {repo} @ {tag}")
   ```

6. **Conditions**: Use `cli` package for messages
   ```r
   cli::cli_alert_info("Starting upload")
   cli::cli_alert_success("Upload complete")
   cli::cli_alert_warning("File missing")
   cli::cli_abort("Error occurred")
   ```

### Documentation Style

**Roxygen2 format**:

```r
#' Upload to nflverse release
#'
#' @param files vector of filepaths to upload
#' @param tag release name
#' @param ... currently not used
#' @param repo repository to upload to, default: `"nflverse/nflverse-data"`
#' @param overwrite If `TRUE` (the default) existing files will be overwritten
#'
#' @export
nflverse_upload <- function(files, tag, ..., repo = "nflverse/nflverse-data", overwrite = TRUE) {
  # Implementation
}
```

**Key elements**:
- Title (first line)
- Blank line
- Description (if needed)
- `@param` for each parameter
- `@export` for exported functions
- `@import` or `@importFrom` for dependencies

### Error Handling

**Use cli for informative errors**:

```r
if (condition_failed) {
  cli::cli_abort(
    "The GitHub CLI is not available! \\
    Please visit {.url https://github.com/cli/cli#installation} \\
    for install instructions."
  )
}
```

**Validate inputs**:

```r
stopifnot(
  is.data.frame(data_frame),
  is.character(file_name) && length(file_name) == 1,
  is.character(release_tag) && length(release_tag) == 1
)
```

### File Organization

- **One major function per file** (or closely related functions)
- **Internal helpers** prefixed with `.` (e.g., `.invoke_cli_command`)
- **Keep functions focused** - single responsibility
- **Use descriptive names** - prefer clarity over brevity

---

## Common Tasks

### Task 1: Add New Exported Function

1. **Write function** in appropriate R/ file (or create new file)
   ```r
   #' Function description
   #' @param arg1 description
   #' @export
   my_function <- function(arg1) {
     # Implementation
   }
   ```

2. **Document with Roxygen**
   ```r
   devtools::document()
   ```

3. **Test function**
   ```r
   devtools::load_all()
   my_function(test_arg)
   ```

4. **Commit changes**
   ```bash
   git add R/my_file.R man/ NAMESPACE
   git commit -m "Add my_function for [purpose]"
   ```

### Task 2: Upload Data to Release

**From R session**:

```r
# Option 1: Use nflverse_save (recommended)
nflverse_save(
  data_frame = my_data,
  file_name = "player_stats_2024",
  nflverse_type = "player stats",
  release_tag = "player_stats"
)

# Option 2: Manual upload
saveRDS(my_data, "temp/my_file.rds")
nflverse_upload(
  files = "temp/my_file.rds",
  tag = "player_stats"
)
```

**From GitHub Actions**:

```yaml
- name: Upload to nflverse-data
  run: |
    Rscript -e '
      nflversedata::nflverse_save(
        data_frame = readRDS("processed_data.rds"),
        file_name = "player_stats_2024",
        nflverse_type = "player stats",
        release_tag = "player_stats"
      )
    '
```

### Task 3: Archive a Release

**Manual archiving**:

```r
nflverse_archive(
  release_name = "pbp",
  archive_tag = "archive-2024-01-15"
)
```

**Via GitHub Actions**: Triggered automatically via schedule or workflow_dispatch

### Task 4: Update README

1. **Edit README.Rmd** (NOT README.md)
2. **Update content** (text, code chunks, tables)
3. **Regenerate README.md**:
   ```r
   rmarkdown::render("README.Rmd")
   ```
4. **Commit both files**:
   ```bash
   git add README.Rmd README.md
   git commit -m "Update README with [changes]"
   ```

### Task 5: Check GitHub Rate Limits

```r
# Check rate limit status
nflversedata::gh_cli_rate_limits()

# Non-verbose (returns data invisibly)
limits <- nflversedata::gh_cli_rate_limits(verbose = FALSE)
```

### Task 6: Query Release Information

```r
# List all release tags
tags <- nflversedata::gh_cli_release_tags()

# Get assets for specific release
assets <- nflversedata::gh_cli_release_assets(tag = "pbp")

# View asset information
print(assets)  # Shows name, size, downloads, last_update, url
```

### Task 7: Add New GitHub Actions Workflow

1. **Create workflow file** in `.github/workflows/`
2. **Define triggers** (schedule, push, workflow_dispatch)
3. **Set up R environment**:
   ```yaml
   steps:
     - uses: actions/checkout@v4
     - uses: r-lib/actions/setup-r@v2
       with:
         r-version: 'release'
         use-public-rspm: true
     - uses: r-lib/actions/setup-r-dependencies@v2
       with:
         cache-version: 1
         extra-packages: |
           local::.
           nflverse/nflreadr
   ```
4. **Add execution steps**
5. **Set environment variables**:
   ```yaml
   env:
     GITHUB_PAT: ${{ secrets.NFLVERSE_GH_TOKEN }}
     GH_TOKEN: ${{ secrets.NFLVERSE_GH_TOKEN }}
   ```
6. **Test with workflow_dispatch** before enabling schedule

### Task 8: Work with Betting Analytics

```bash
# Set up Python environment
cd betting_analytics
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt

# Configure API key
# Edit config/config.yaml

# Run examples
python examples/example_ev_scanner.py
python examples/example_parlay_builder.py

# Run tests
pytest tests/
```

---

## Testing & Quality Assurance

### R Package Testing

**Run checks**:
```r
devtools::check()
```

**Load and test interactively**:
```r
devtools::load_all()
# Test functions interactively
```

**Build package**:
```r
devtools::build()
```

### Python Testing

**Run pytest**:
```bash
cd betting_analytics
pytest tests/
```

### Manual Testing Checklist

Before committing changes:

- [ ] R package loads without errors: `devtools::load_all()`
- [ ] Functions work as expected with test data
- [ ] Documentation is up to date: `devtools::document()`
- [ ] README.md regenerated if README.Rmd changed
- [ ] No sensitive data (API keys, tokens) in code
- [ ] `.gitignore` updated if new file types added
- [ ] GitHub CLI commands tested if modified gh_cli.R

### Continuous Integration

- **test.yaml**: Runs on pull requests
- **Automated checks**: Package builds, tests pass
- **Review required**: Before merging to main

---

## Best Practices for AI Assistants

### Before Making Changes

1. **Read existing code** - Understand patterns before modifying
2. **Check NAMESPACE** - See what's currently exported
3. **Review recent commits** - Understand recent changes
4. **Read documentation** - man/ files show expected behavior

### When Adding Features

1. **Follow existing patterns** - Match code style and structure
2. **Use helper functions** - Leverage existing utilities (`.invoke_cli_command`, etc.)
3. **Document thoroughly** - Roxygen comments for all exported functions
4. **Update NAMESPACE** - Via `devtools::document()`, not manually
5. **Consider backwards compatibility** - Don't break existing workflows

### When Modifying Workflows

1. **Understand triggers** - Schedule vs. dispatch vs. push
2. **Test with workflow_dispatch** - Before enabling schedule
3. **Monitor secrets** - Use appropriate tokens
4. **Check dependencies** - R version, package versions
5. **Verify environment variables** - Ensure all required vars are set

### When Working with Data

1. **Preserve attributes** - Use `nflverse_save()` to maintain metadata
2. **Enforce types** - season/week as integers
3. **Use consistent timezone** - `nflreadr::nflverse_data_timezone`
4. **Multiple formats** - Provide rds, csv, parquet, qs unless specified otherwise
5. **Include timestamps** - Automatic with `nflverse_upload()`

### When Documenting

1. **Update README.Rmd** - Not README.md directly
2. **Use Roxygen2** - For function documentation
3. **Include examples** - In documentation and comments
4. **Explain "why"** - Not just "what"
5. **Link to related functions** - Cross-reference in docs

### Git Workflow for AI Assistants

1. **Branch naming**: `claude/descriptive-name-sessionid`
2. **Commit messages**: Concise, descriptive, focused on "why"
3. **Push with retry**: Handle network failures gracefully
4. **No force push**: To main/master (ever)
5. **Clean history**: Logical commits, not WIP spam

### Error Handling

1. **Use cli package** - For user-friendly messages
2. **Validate inputs early** - stopifnot() or custom checks
3. **Fail gracefully** - Informative error messages
4. **Clean up resources** - Remove temp files even on error
5. **Log appropriately** - Info, warning, error levels

---

## Important Files Reference

### Critical - Never Edit Manually

- `NAMESPACE` - Auto-generated by roxygen2
- `man/*.Rd` - Auto-generated documentation
- `README.md` - Generated from README.Rmd

### Always Edit These Source Files

- `R/*.R` - All function implementations
- `README.Rmd` - Source for README
- `DESCRIPTION` - Package metadata
- `.github/workflows/*.yaml` - Workflow definitions

### Configuration Files

- `.Renviron` - Local environment variables (git-ignored)
- `.Renviron-example` - Template for .Renviron
- `betting_analytics/config/config.yaml` - Betting analytics config
- `.gitignore` - Git exclusions

### Development Scripts

- `dev/run_archive.R` - Executed by archive workflow
- `dev/run_s3_archive.R` - Executed by S3 archive workflow
- `dev/reupload_assets.R` - Utility for re-uploading

---

## Useful Commands Reference

### R Package Development

```r
# Load package for development
devtools::load_all()

# Generate documentation
devtools::document()

# Run checks
devtools::check()

# Build package
devtools::build()

# Install package locally
devtools::install()

# Regenerate README
rmarkdown::render("README.Rmd")
```

### Git Commands

```bash
# Create feature branch
git checkout -b claude/feature-name-sessionid

# Stage and commit
git add .
git commit -m "Descriptive commit message"

# Push with upstream
git push -u origin claude/feature-name-sessionid

# Check status
git status

# View recent commits
git log --oneline -10
```

### GitHub CLI Commands

```bash
# List releases
gh release list -R nflverse/nflverse-data

# View release
gh release view pbp -R nflverse/nflverse-data

# Upload to release
gh release upload pbp file.rds -R nflverse/nflverse-data --clobber

# Check rate limit
gh api rate_limit
```

### Python (Betting Analytics)

```bash
# Install dependencies
cd betting_analytics
pip install -r requirements.txt

# Run examples
python examples/example_ev_scanner.py

# Run tests
pytest tests/

# Run with demo mode
python examples/example_live_monitor.py --demo
```

---

## Troubleshooting

### Common Issues

**Issue**: "GitHub CLI not available"
- **Solution**: Install gh CLI - https://github.com/cli/cli#installation
- Verify with: `gh --version`

**Issue**: NAMESPACE conflicts after editing
- **Solution**: Never edit NAMESPACE manually
- Regenerate with: `devtools::document()`

**Issue**: README.md changes not showing
- **Solution**: Edit README.Rmd and regenerate
- Command: `rmarkdown::render("README.Rmd")`

**Issue**: Upload fails with authentication error
- **Solution**: Set GITHUB_PAT / GH_TOKEN environment variables
- Check token permissions: read/write for contents and releases

**Issue**: Function not exported
- **Solution**: Add `#' @export` to function documentation
- Run: `devtools::document()`

**Issue**: GitHub Actions workflow not running
- **Solution**: Check workflow file syntax (YAML)
- Verify schedule cron expression
- Check if repository had recent activity (heartbeat)

### Getting Help

1. **Check existing code** - Similar functions in R/ directory
2. **Review documentation** - man/ files and README
3. **Check GitHub Issues** - https://github.com/nflverse/nflverse-data/issues
4. **NFLverse Documentation** - https://nflverse.nflverse.com/
5. **nflreadr docs** - https://nflreadr.nflverse.com/

---

## Repository Metadata

- **Package Name**: nflversedata
- **Version**: 0.0.14
- **License**: CC BY 4.0
- **Authors**: Tan Ho, Sebastian Carl
- **URL**: https://github.com/nflverse/nflverse-data
- **Issues**: https://github.com/nflverse/nflverse-data/issues

---

## Summary for AI Assistants

### Quick Reference

**This repository is**:
- An R package providing data upload/archive functions
- A data storage repository using GitHub Releases
- Home to a Python betting analytics module
- Automated via GitHub Actions

**Key principles**:
- ALWAYS edit README.Rmd, not README.md
- NEVER edit NAMESPACE or man/ files manually
- Use `nflverse_save()` for data uploads
- Maintain attribute metadata on data frames
- Document with Roxygen2
- Follow tidyverse style conventions
- Use native pipe `|>` over magrittr `%>%`

**Common workflows**:
- Add function → Document → Commit R/ and auto-generated files
- Update data → Use nflverse_save() → Verify upload
- Change workflow → Test with workflow_dispatch → Enable schedule
- Update docs → Edit .Rmd → Regenerate → Commit both

**Essential checks before committing**:
- [ ] `devtools::load_all()` works
- [ ] `devtools::document()` run if functions changed
- [ ] README.Rmd rendered if changed
- [ ] No secrets in code
- [ ] Tests pass (if applicable)

---

**End of CLAUDE.md**
