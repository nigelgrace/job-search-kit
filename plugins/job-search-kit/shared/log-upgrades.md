# Job logs from earlier versions

Read this only when a header is missing from the log, or no row carries a search's label.

## Adding missing headers

Write any of these that is missing into row 1, at the end of its tab, before writing anything else. Never move or overwrite existing columns.

| Tab | Column and header |
| --- | --- |
| `Shortlisted` | R `Score breakdown`, S `ATS coverage`, T `Source job ID`, U `Suggested bullet order`, V `Search label`, W `Job number`, X `Status date`, Y `Follow-up date` |
| `Reviewed` | K `Score breakdown` |
| `Runs` | N `Last row used in Shortlisted`, O `Last row used in Reviewed` |

## Finding a job from before version 0.6.0

Rows from those searches have no label. That search's rows are the rows after the previous `Runs` row's "Last row used in Shortlisted" (column N), up to and including its own value. Job [n] is the n-th row of that range.
