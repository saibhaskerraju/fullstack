/**
 * @name Home-made control or panel
 * @description Controls and panels come from shadcn/ui (components/ui), which handles keyboard and screen readers.
 * @kind problem
 * @problem.severity error
 * @id app/typescript/home-made-control
 * @precision high
 * @tags maintainability
 */

import javascript

/** The HTML tag an element renders, also when it is held in a variable. */
string tagOf(JsxElement element) {
  result = element.getNameExpr().(Label).getName() or
  result = element.getNameExpr().flow().getStringValue() or
  result = element.getNameExpr().flow().getALocalSource().getStringValue()
}

string problemWith(JsxElement element) {
  exists(string tag |
    tag = tagOf(element) and tag = ["button", "input", "select", "textarea", "dialog", "table"]
  |
    result = "a plain <" + tag + ">"
  )
  or
  tagOf(element) = ["div", "span", "p", "li"] and
  exists(element.getAttributeByName("onClick")) and
  result = "a clickable <" + tagOf(element) + ">"
  or
  exists(string classes |
    classes = element.getAttributeByName("className").getStringValue() and
    classes.regexpMatch("(.*\\s)?fixed(\\s.*)?") and
    classes.regexpMatch("(.*\\s)?inset(-y)?-0(\\s.*)?") and
    result = "a home-made panel or dialog"
  )
}

from JsxElement element, string problem
where
  problem = problemWith(element) and
  not element.getFile().getRelativePath().matches("%components/ui/%")
select element,
  "This is " + problem + ". Use the shadcn/ui component, or add it: npx shadcn@latest add <name>."
