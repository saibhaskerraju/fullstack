/**
 * @name UI library other than shadcn/ui
 * @description Screens import from components/ui; only the files there use Radix directly.
 * @kind problem
 * @problem.severity error
 * @id app/typescript/other-ui-library
 * @precision high
 * @tags maintainability
 */

import javascript

from ImportDeclaration imported, string name
where
  name = imported.getImportedPathString() and
  name.regexpMatch("(@mui|@material-ui|@chakra-ui|@mantine|@headlessui|@radix-ui|@fluentui|antd|radix-ui|react-bootstrap|semantic-ui-react)(/.*)?") and
  not imported.getFile().getRelativePath().matches("%components/ui/%")
select imported, "Use the shadcn/ui components in components/ui instead of '" + name + "'."
