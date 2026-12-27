/**
 * @name JWT accepted without full checks
 * @description Every jwt.decode names its algorithms and audience, and turns no check off.
 * @kind problem
 * @problem.severity error
 * @id app/python/weak-jwt
 * @precision high
 * @tags security
 */

import python
import semmle.python.ApiGraphs

API::CallNode decode() {
  result = API::moduleImport("jwt").getMember("decode").getACall() or
  result = API::moduleImport("jose").getMember("jwt").getMember("decode").getACall()
}

/** An `options` entry such as `"verify_exp": False`. */
predicate turnsOff(API::CallNode call, string check) {
  exists(Dict options, KeyValuePair item |
    options = call.getKeywordParameter("options").getAValueReachingSink().asExpr() and
    item = options.getAnItem() and
    check = item.getKey().(StringLiteral).getText() and
    check.matches("verify_%") and
    item.getValue() instanceof False
  )
}

from API::CallNode call, string problem
where
  call = decode() and
  exists(call.getLocation().getFile().getRelativePath()) and
  (
    exists(string check | turnsOff(call, check) and problem = "turns off " + check)
    or
    not exists(call.getParameter(2, "algorithms")) and problem = "does not name its algorithms"
    or
    not exists(call.getKeywordParameter("audience")) and problem = "does not check the audience"
  )
select call, "This jwt.decode " + problem + "."
