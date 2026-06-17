test_that("create_timestamp_file writes timestamp.txt and timestamp.json to tempdir", {
  paths <- create_timestamp_file()
  expect_length(paths, 2)
  expect_true(all(file.exists(paths)))

  txt_path <- paths[grepl("timestamp\\.txt$", paths)]
  json_path <- paths[grepl("timestamp\\.json$", paths)]
  expect_gt(nchar(readLines(txt_path)), 0)

  parsed <- jsonlite::fromJSON(json_path)
  expect_true("last_updated" %in% names(parsed))

  unlink(paths)
})

test_that("nflverse_upload appends timestamp files and forwards to gh_cli_release_upload", {
  test_file <- tempfile()
  writeLines("x", test_file)

  captured <- NULL
  local_mocked_bindings(
    gh_cli_release_upload = function(files, tag, ..., repo = "nflverse/nflverse-data", overwrite = TRUE) {
      captured <<- list(files = files, tag = tag, repo = repo, overwrite = overwrite)
      invisible(TRUE)
    }
  )

  nflverse_upload(files = test_file, tag = "v1")

  expect_true(test_file %in% captured$files)
  expect_true(any(grepl("timestamp\\.txt$", captured$files)))
  expect_true(any(grepl("timestamp\\.json$", captured$files)))
  expect_equal(captured$tag, "v1")

  unlink(test_file)
})

test_that("nflverse_upload forwards repo and overwrite arguments", {
  test_file <- tempfile()
  writeLines("x", test_file)

  captured <- NULL
  local_mocked_bindings(
    gh_cli_release_upload = function(files, tag, ..., repo = "nflverse/nflverse-data", overwrite = TRUE) {
      captured <<- list(repo = repo, overwrite = overwrite)
      invisible(TRUE)
    }
  )

  nflverse_upload(files = test_file, tag = "v1", repo = "org/repo", overwrite = FALSE)

  expect_equal(captured$repo, "org/repo")
  expect_false(captured$overwrite)

  unlink(test_file)
})

test_that("nflverse_save errors when data_frame is not a data.frame", {
  expect_error(
    nflverse_save(data_frame = list(a = 1), file_name = "x", nflverse_type = "t", release_tag = "v1")
  )
})

test_that("nflverse_save errors on non-scalar or wrong-type arguments", {
  df <- data.frame(a = 1)
  expect_error(nflverse_save(df, file_name = c("a", "b"), nflverse_type = "t", release_tag = "v1"))
  expect_error(nflverse_save(df, file_name = "a", nflverse_type = 1, release_tag = "v1"))
})

test_that("nflverse_save rejects file_types outside the supported set", {
  df <- data.frame(a = 1)
  expect_error(
    nflverse_save(df, file_name = "x", nflverse_type = "t", release_tag = "v1", file_types = "txt")
  )
})

test_that("nflverse_save coerces season and week columns to integer", {
  df <- data.frame(season = c("2020", "2021"), week = c("1", "2"), value = 1:2)

  captured <- NULL
  local_mocked_bindings(
    nflverse_upload = function(files, tag, ..., repo = "nflverse/nflverse-data") {
      captured <<- files
      invisible(TRUE)
    }
  )

  nflverse_save(df, file_name = "test_data", nflverse_type = "test", release_tag = "v1", file_types = "rds")

  rds_path <- captured[grepl("\\.rds$", captured)]
  saved <- readRDS(rds_path)
  expect_type(saved$season, "integer")
  expect_type(saved$week, "integer")

  unlink(rds_path)
})

test_that("nflverse_save writes rds and csv files and forwards their paths to nflverse_upload", {
  df <- data.frame(a = 1:3, b = letters[1:3])

  captured <- NULL
  local_mocked_bindings(
    nflverse_upload = function(files, tag, ..., repo = "nflverse/nflverse-data") {
      captured <<- list(files = files, tag = tag, repo = repo)
      invisible(TRUE)
    }
  )

  nflverse_save(
    df,
    file_name = "sample",
    nflverse_type = "sample_type",
    release_tag = "v2",
    file_types = c("rds", "csv"),
    repo = "org/repo"
  )

  expect_equal(captured$tag, "v2")
  expect_equal(captured$repo, "org/repo")
  expect_true(any(grepl("sample\\.rds$", captured$files)))
  expect_true(any(grepl("sample\\.csv$", captured$files)))
  expect_true(all(file.exists(captured$files)))

  unlink(captured$files)
})

test_that("nflverse_save attaches nflverse_type and nflverse_timestamp attributes before saving", {
  df <- data.frame(a = 1)

  captured <- NULL
  local_mocked_bindings(
    nflverse_upload = function(files, tag, ..., repo = "nflverse/nflverse-data") {
      captured <<- files
      invisible(TRUE)
    }
  )

  nflverse_save(df, file_name = "attrs", nflverse_type = "my_type", release_tag = "v1", file_types = "rds")

  rds_path <- captured[grepl("\\.rds$", captured)]
  saved <- readRDS(rds_path)
  expect_equal(attr(saved, "nflverse_type"), "my_type")
  expect_true(!is.null(attr(saved, "nflverse_timestamp")))

  unlink(rds_path)
})
