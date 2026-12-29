const Tag = "button";

export function Bad({ save }: { save: () => void }) {
  return (
    <main>
      <button type="button">Save</button>
      <Tag>Disguised</Tag>
      <input aria-label="Name" />
      <div onClick={save}>Save</div>
      <div className="fixed inset-y-0 right-0 w-80">Panel</div>
    </main>
  );
}
