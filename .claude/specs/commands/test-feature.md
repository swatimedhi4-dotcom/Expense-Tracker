---
description: Write and run tests for a specific Spendly feature using the feature spec name as an argument.
allowed-tools:
  - Task
  - Read
  - Glob
  - Grep
  - Bash
---

# Test Feature

Use the feature spec path provided in `$ARGUMENTS` to write and run tests for the specified Spendly feature.

## Step 1: Write Tests

Delegate the test-writing task to the `spendly-test-writer` subagent.

- Pass the feature spec path from `$ARGUMENTS`.
- Ask the subagent to read and understand the feature specification.
- Generate the appropriate test file for the feature.
- Ensure the tests cover the expected functionality and requirements mentioned in the spec.

## Step 2: Run Tests

Delegate the test execution task to the `spendly-test-runner` subagent.

- Pass the same feature spec path from `$ARGUMENTS`.
- Ask the subagent to locate and execute the generated test file.
- Check whether the tests pass or fail.
- Report any errors or failures found during execution.

## Output Format

After completing both steps, provide a final summary in the following table:

| Details | Result |
|---|---|
| Spec Name | Feature specification name |
| Test File Path | Path of the generated test file |
| Total Tests | Number of tests executed |
| Passed Tests | Number of tests passed |
| Failed Tests | Number of tests failed |
| Overall Status | PASS / FAIL |

Include a brief explanation of any test failures, if applicable.