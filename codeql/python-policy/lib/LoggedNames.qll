/** Finds values that reach a log line, chosen by the name they have in the code. */

import python
import semmle.python.Concepts
import semmle.python.dataflow.new.DataFlow
import semmle.python.dataflow.new.TaintTracking

/** The name of a variable, attribute, or constant key such as `body["token"]`. */
string nameOf(Expr e) {
  result = e.(Name).getId() or
  result = e.(Attribute).getName() or
  result = e.(Subscript).getIndex().(StringLiteral).getText()
}

/** What counts as unsafe to log. */
bindingset[name]
signature predicate unsafeName(string name);

/** Follows values with an unsafe name to a log call, also through f-strings and variables. */
module ToLog<unsafeName/1 isUnsafe> {
  private module Config implements DataFlow::ConfigSig {
    predicate isSource(DataFlow::Node node) {
      exists(Expr e | e = node.asExpr() and exists(e.getLocation().getFile().getRelativePath()) |
        isUnsafe(nameOf(e).toLowerCase()) and
        (e.(Name).isUse() or e instanceof Attribute or e instanceof Subscript)
      )
    }

    predicate isSink(DataFlow::Node node) { node = any(Logging log).getAnInput() }

    // Sizes and one-way hashes are what the logs should carry.
    predicate isBarrier(DataFlow::Node node) {
      node.asExpr().(Call).getFunc().(Name).getId() = ["len", "bool", "type", "hash"]
    }

    // Report the name nearest to the log call, once.
    predicate isBarrierIn(DataFlow::Node node) { isSource(node) }
  }

  import TaintTracking::Global<Config>
}
