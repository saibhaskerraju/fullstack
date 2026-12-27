import { Button } from "./components/ui/button";

export function Good({ save }: { save: () => void }) {
  return (
    <main className="flex min-h-screen">
      <header className="fixed top-0">Title</header>
      <form onSubmit={save}>
        <Button onClick={save}>Save</Button>
      </form>
    </main>
  );
}
