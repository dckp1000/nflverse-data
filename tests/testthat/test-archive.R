test_that("nflverse_archive does not forward file_type or repo to .nflverse_download_assets (known bug)", {
  # nflverse_archive() calls `.nflverse_download_assets(release_name)`, passing
  # only release_name positionally. The file_type/repo arguments accepted by
  # nflverse_archive() are silently dropped, so .nflverse_download_assets()
  # always falls back to its own defaults regardless of what the caller asked
  # for. This test documents that behavior.
  captured <- NULL
  local_mocked_bindings(
    .nflverse_download_assets = function(release_tag,
                                         file_type = ".rds",
                                         download_dir = tempdir(),
                                         repo = "nflverse/nflverse-data") {
      captured <<- list(release_tag = release_tag, file_type = file_type, repo = repo)
      character(0)
    },
    gh_cli_release_upload = function(files, tag, ..., repo = "nflverse/nflverse-data", overwrite = TRUE) {
      invisible(TRUE)
    }
  )

  nflverse_archive(
    release_name = "weekly_player_stats",
    archive_tag = "archive_v1",
    file_type = ".csv",
    repo = "someorg/somerepo"
  )

  expect_equal(captured$release_tag, "weekly_player_stats")
  expect_equal(captured$file_type, ".rds")
  expect_equal(captured$repo, "nflverse/nflverse-data")
})

test_that("nflverse_archive always uploads to the nflverse-data-archives repo", {
  captured_repo <- NULL
  local_mocked_bindings(
    .nflverse_download_assets = function(release_tag,
                                         file_type = ".rds",
                                         download_dir = tempdir(),
                                         repo = "nflverse/nflverse-data") character(0),
    gh_cli_release_upload = function(files, tag, ..., repo = "nflverse/nflverse-data", overwrite = TRUE) {
      captured_repo <<- repo
      invisible(TRUE)
    }
  )

  nflverse_archive(release_name = "x", archive_tag = "v1", repo = "someorg/somerepo")

  expect_equal(captured_repo, "nflverse/nflverse-data-archives")
})

test_that("nflverse_archive removes the downloaded temp directory after uploading", {
  tmp_root <- tempfile()
  dir.create(tmp_root)
  fake_dir <- file.path(tmp_root, "release_assets")
  dir.create(fake_dir)
  fake_file <- file.path(fake_dir, "a.rds")
  writeLines("x", fake_file)

  local_mocked_bindings(
    .nflverse_download_assets = function(release_tag,
                                         file_type = ".rds",
                                         download_dir = tempdir(),
                                         repo = "nflverse/nflverse-data") fake_file,
    gh_cli_release_upload = function(files, tag, ..., repo = "nflverse/nflverse-data", overwrite = TRUE) {
      invisible(TRUE)
    }
  )

  nflverse_archive(release_name = "x", archive_tag = "v1")

  expect_false(dir.exists(fake_dir))
})

test_that(".nflverse_download_assets filters assets by file_type and downloads only the matches", {
  fake_assets <- data.frame(
    name = c("data.rds", "data.csv"),
    size = c(100, 200),
    downloads = c(1, 2),
    last_update = c("2024-01-01", "2024-01-01"),
    url = c("https://example.com/data.rds", "https://example.com/data.csv"),
    size_string = c("100 B", "200 B"),
    stringsAsFactors = FALSE
  )

  local_mocked_bindings(
    gh_cli_release_assets = function(tag, ..., repo = "nflverse/nflverse-data") fake_assets
  )
  local_mocked_bindings(
    multi_download = function(urls, destfiles, ...) {
      for (f in destfiles) writeLines("x", f)
      data.frame(success = rep(TRUE, length(urls)))
    },
    .package = "curl"
  )

  download_dir <- tempfile()
  dir.create(download_dir)

  result <- .nflverse_download_assets(release_tag = "v1", file_type = ".rds", download_dir = download_dir)

  expect_length(result, 1)
  expect_match(result, "data\\.rds$")

  unlink(download_dir, recursive = TRUE)
})

test_that(".nflverse_download_assets creates the save directory if it doesn't exist", {
  fake_assets <- data.frame(
    name = "data.rds",
    size = 100,
    downloads = 1,
    last_update = "2024-01-01",
    url = "https://example.com/data.rds",
    size_string = "100 B",
    stringsAsFactors = FALSE
  )

  local_mocked_bindings(
    gh_cli_release_assets = function(tag, ..., repo = "nflverse/nflverse-data") fake_assets
  )
  local_mocked_bindings(
    multi_download = function(urls, destfiles, ...) {
      for (f in destfiles) writeLines("x", f)
      data.frame(success = rep(TRUE, length(urls)))
    },
    .package = "curl"
  )

  download_dir <- tempfile()
  expect_false(dir.exists(download_dir))

  .nflverse_download_assets(release_tag = "v1", file_type = ".rds", download_dir = download_dir)

  expect_true(dir.exists(file.path(download_dir, "v1")))

  unlink(download_dir, recursive = TRUE)
})
