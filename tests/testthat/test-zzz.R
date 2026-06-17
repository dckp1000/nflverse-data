test_that(".onLoad falls back GH_TOKEN to GITHUB_PAT in non-interactive sessions", {
  withr::local_envvar(
    GH_TOKEN = NA,
    GITHUB_PAT = "test-pat-value",
    NFLVERSE.UPLOAD.INSIST = "false"
  )

  # testthat runs are inherently non-interactive, so interactive() is FALSE
  # here without needing to mock it.
  .onLoad(lib = NULL, pkg = NULL)

  expect_equal(Sys.getenv("GH_TOKEN"), "test-pat-value")
})

test_that(".onLoad does not overwrite an already-set GH_TOKEN", {
  withr::local_envvar(
    GH_TOKEN = "existing-token",
    GITHUB_PAT = "test-pat-value",
    NFLVERSE.UPLOAD.INSIST = "false"
  )

  .onLoad(lib = NULL, pkg = NULL)

  expect_equal(Sys.getenv("GH_TOKEN"), "existing-token")
})

test_that(".onLoad wraps nflverse_upload with retry logic when NFLVERSE.UPLOAD.INSIST is true", {
  original_fn <- get("nflverse_upload", envir = rlang::ns_env("nflversedata"))
  withr::defer(assign("nflverse_upload", original_fn, envir = rlang::ns_env("nflversedata")))

  withr::local_envvar(
    NFLVERSE.UPLOAD.INSIST = "true",
    NFLVERSE.UPLOAD.MAX_TIMES = "1",
    NFLVERSE.UPLOAD.PAUSE_BASE = "0.01",
    NFLVERSE.UPLOAD.PAUSE_MIN = "0.01",
    GH_TOKEN = "x"
  )

  expect_no_error(.onLoad(lib = NULL, pkg = NULL))

  wrapped_fn <- get("nflverse_upload", envir = rlang::ns_env("nflversedata"))
  expect_false(identical(wrapped_fn, original_fn))
})

test_that(".onLoad does not wrap nflverse_upload when NFLVERSE.UPLOAD.INSIST is false", {
  original_fn <- get("nflverse_upload", envir = rlang::ns_env("nflversedata"))
  withr::local_envvar(NFLVERSE.UPLOAD.INSIST = "false", GH_TOKEN = "x")

  .onLoad(lib = NULL, pkg = NULL)

  current_fn <- get("nflverse_upload", envir = rlang::ns_env("nflversedata"))
  expect_identical(current_fn, original_fn)
})
