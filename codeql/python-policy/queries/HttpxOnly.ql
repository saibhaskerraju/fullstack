/**
 * @name HTTP client other than httpx
 * @description Outbound HTTP goes through httpx.AsyncClient.
 * @kind problem
 * @problem.severity error
 * @id app/python/httpx-only
 * @precision high
 * @tags maintainability
 */

import python

from ImportExpr imported, string name
where
  exists(imported.getLocation().getFile().getRelativePath()) and
  name = imported.getImportedModuleName() and
  name.regexpMatch("(requests|urllib3|aiohttp|httplib2|urllib\\.request|http\\.client)(\\..*)?")
select imported, "Use httpx.AsyncClient instead of '" + name + "'."
