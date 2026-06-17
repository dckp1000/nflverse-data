test_that(".cli_parse_json strips ANSI escape codes before parsing", {
  ansi_json <- c("\033[1m{\"a\": 1, \"b\": \"x\"}\033[0m")
  out <- .cli_parse_json(cli_output = ansi_json)
  expect_equal(out$a, 1)
  expect_equal(out$b, "x")
})

test_that(".cli_parse_json collapses multi-line cli_output before parsing", {
  multi_line <- c("{\"a\":", "1,", "\"b\": 2}")
  out <- .cli_parse_json(cli_output = multi_line)
  expect_equal(out$a, 1)
  expect_equal(out$b, 2)
})

test_that(".cli_parse_json simplifies a JSON array into a data frame", {
  json_array <- '[{"name": "x", "size": 1}, {"name": "y", "size": 2}]'
  out <- .cli_parse_json(cli_output = json_array)
  expect_s3_class(out, "data.frame")
  expect_equal(out$name, c("x", "y"))
  expect_equal(out$size, c(1, 2))
})

test_that(".invoke_cli_command returns stdout for a successful command", {
  out <- .invoke_cli_command(cli_command = "echo hello")
  expect_equal(out, "hello")
})

test_that(".invoke_cli_command aborts when the shell command fails", {
  expect_error(.invoke_cli_command(cli_command = "exit 1"))
})

test_that("gh_cli_available returns TRUE invisibly when the gh cli is installed", {
  skip_if_not(nzchar(Sys.which("gh")), "gh CLI not installed on this machine")
  expect_true(gh_cli_available())
})

test_that("gh_cli_release_tags parses tagName out of the gh cli JSON output", {
  local_mocked_bindings(
    gh_cli_available = function() invisible(TRUE),
    .invoke_cli_command = function(cli_command) '[{"tagName": "v1"}, {"tagName": "v2"}]'
  )
  tags <- gh_cli_release_tags(repo = "nflverse/nflverse-data")
  expect_equal(tags, c("v1", "v2"))
})

test_that("gh_cli_release_tags checks gh cli availability before invoking the command", {
  local_mocked_bindings(
    gh_cli_available = function() cli::cli_abort("gh cli not available"),
    .invoke_cli_command = function(cli_command) stop("should not be called")
  )
  expect_error(gh_cli_release_tags(), "gh cli not available")
})

test_that("gh_cli_rate_limits returns the parsed rate object invisibly", {
  rate_json <- '{"rate": {"limit": 5000, "remaining": 4999, "reset": 1700000000}}'
  local_mocked_bindings(
    gh_cli_available = function() invisible(TRUE),
    .invoke_cli_command = function(cli_command) rate_json
  )
  out <- gh_cli_rate_limits(verbose = FALSE)
  expect_equal(out$rate$limit, 5000)
  expect_equal(out$rate$remaining, 4999)
  expect_true("reset_parsed" %in% names(out$rate))
})

test_that("gh_cli_release_upload exits early without uploading when no files exist", {
  missing_file <- file.path(tempdir(), "this-file-does-not-exist.rds")
  local_mocked_bindings(
    gh_cli_available = function() stop("should not be called when there is nothing to upload")
  )
  result <- suppressWarnings(gh_cli_release_upload(files = missing_file, tag = "v1"))
  expect_false(result)
})

test_that("gh_cli_release_upload uploads only the files that exist", {
  existing_file <- tempfile()
  writeLines("data", existing_file)
  missing_file <- file.path(tempdir(), "this-file-does-not-exist.rds")

  invoked_with <- NULL
  local_mocked_bindings(
    gh_cli_available = function() invisible(TRUE),
    .invoke_cli_command = function(cli_command) {
      invoked_with <<- cli_command
      ""
    }
  )

  result <- suppressWarnings(
    gh_cli_release_upload(files = c(existing_file, missing_file), tag = "v1", repo = "nflverse/nflverse-data")
  )

  expect_true(result)
  expect_match(invoked_with, basename(existing_file), fixed = TRUE)
  expect_false(grepl(basename(missing_file), invoked_with, fixed = TRUE))

  unlink(existing_file)
})
