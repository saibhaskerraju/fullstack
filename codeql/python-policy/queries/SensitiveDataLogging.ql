/**
 * @name Secret or personal data in a log
 * @description Passwords, tokens, keys and personal identifiers must never reach a log.
 * @kind problem
 * @problem.severity error
 * @id app/python/sensitive-data-logging
 * @precision high
 * @tags security
 */

import python
import lib.LoggedNames

bindingset[name]
predicate sensitive(string name) {
  name.regexpMatch("(.*_)?(password|passwd|secret|token|api_?key|private_key|authorization|auth_header|bearer|ssn|credit_?card|card_number|cvv)(_value)?")
}

from DataFlow::Node source, DataFlow::Node sink
where ToLog<sensitive/1>::flow(source, sink)
select sink, "This logs '" + nameOf(source.asExpr()) + "'. Log an id or a size instead."
