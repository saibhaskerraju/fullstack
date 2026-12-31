// Worked example, removed by `task init`: one module per resource, with typed
// functions whose types come from the generated contract — never hand-written.
import { api, type Schemas } from "@/lib/api/client";

export type Todo = Schemas["TodoRead"];
export type TodoCreate = Schemas["TodoCreate"];
export type TodoUpdate = Schemas["TodoUpdate"];
export type TodoPage = Schemas["Page_TodoRead_"];

/** GET /api/v1/todos: one page of todos, newest first. */
export const listTodos = async (): Promise<TodoPage> => {
  const { data } = await api.get<TodoPage>("/v1/todos");
  return data;
};

/** GET /api/v1/todos/{id}: one todo. */
export const getTodo = async (id: string): Promise<Todo> => {
  const { data } = await api.get<Todo>(`/v1/todos/${id}`);
  return data;
};

/** POST /api/v1/todos: create one. */
export const createTodo = async (body: TodoCreate): Promise<Todo> => {
  const { data } = await api.post<Todo>("/v1/todos", body);
  return data;
};

/** PATCH /api/v1/todos/{id}: change only the fields given. */
export const updateTodo = async (
  id: string,
  body: TodoUpdate,
): Promise<Todo> => {
  const { data } = await api.patch<Todo>(`/v1/todos/${id}`, body);
  return data;
};

/** DELETE /api/v1/todos/{id}: remove one. */
export const deleteTodo = async (id: string): Promise<void> => {
  await api.delete(`/v1/todos/${id}`);
};
