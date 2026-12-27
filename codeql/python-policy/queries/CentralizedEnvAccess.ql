/**
 * @name Environment read outside settings.py
 * @description Only app/settings.py reads the environment, so a missing setting fails at startup.
 * @kind problem
 * @problem.severity error
 * @id app/python/centralized-env-access
 * @precision high
 * @tags maintainability
 */

import python
import semmle.python.ApiGraphs

DataFlow::Node environmentRead() {
  result = API::moduleImport("os").getMember("getenv").getACall()
  or
  exists(API::Node environ | environ = API::moduleImport("os").getMember("environ") |
    result = environ.getMember("get").getACall() or
    result = environ.getASubscript().asSource()
  )
}

from DataFlow::Node read, string path
where
  read = environmentRead() and
  path = read.getLocation().getFile().getRelativePath() and
  not path.matches("%app/settings.py")
select read, "Add this setting to app/settings.py and import it from there."
