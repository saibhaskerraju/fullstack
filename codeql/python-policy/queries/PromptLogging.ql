/**
 * @name AI prompt or user text in a log
 * @description Prompts, messages and embeddings hold what users wrote: log their size, not their text.
 * @kind problem
 * @problem.severity error
 * @id app/python/prompt-logging
 * @precision high
 * @tags security
 */

import python
import lib.LoggedNames

bindingset[name]
predicate prompt(string name) {
  name.regexpMatch("(.*_)?(prompt|embedding|system_message|user_message|raw_input)s?(_text)?")
}

from DataFlow::Node source, DataFlow::Node sink
where ToLog<prompt/1>::flow(source, sink)
select sink, "This logs '" + nameOf(source.asExpr()) + "'. Log its size instead."
