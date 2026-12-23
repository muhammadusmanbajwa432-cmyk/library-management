import React, { useMemo, useState } from 'react';
import { Plus } from 'lucide-react';
import { useLibrary } from '../context/LibraryContext';
import { BOOK_CATEGORIES, formatRs } from '../data/constants';
import type { Book } from '../types/library';
import {
  ConfirmDialog,
  EmptyState,
  Field,
  Modal,
  PageHeader,
  StatusText,
  btnPrimaryCls,
  btnSecondaryCls,
  cardCls,
  inputCls,
  tdCls,
  thCls,
} from '../components/ui';

export function BooksPage() {
  const { db, isAdmin, saveBook, archiveBook, addCopy, markCopyRepaired } = useLibrary();
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');
  const [showArchived, setShowArchived] = useState(false);

  // Add/Edit Book Modal
  const [bookModalOpen, setBookModalOpen] = useState(false);
  const [editingBook, setEditingBook] = useState<Book | null>(null);
  const [formError, setFormError] = useState('');
  const [fTitle, setFTitle] = useState('');
  const [fAuthor, setFAuthor] = useState('');
  const [fIsbn, setFIsbn] = useState('');
  const [fCategory, setFCategory] = useState(BOOK_CATEGORIES[0]);
  const [fPublisher, setFPublisher] = useState('');
  const [fEdition, setFEdition] = useState('1st Edition');
  const [fPrice, setFPrice] = useState('');
  const [fShelf, setFShelf] = useState('Block A · Rack 1 · Row 1');
  const [fDesc, setFDesc] = useState('');
  const [fInitialCopies, setFInitialCopies] = useState('2');

  // Copies Modal
  const [activeBookId, setActiveBookId] = useState<string | null>(null);
  const [newAccNo, setNewAccNo] = useState('');
  const [newShelfOverride, setNewShelfOverride] = useState('');
  const [newCopyNotes, setNewCopyNotes] = useState('');
  const [copyError, setCopyError] = useState('');

  // Archive Confirmation
  const [archiveTarget, setArchiveTarget] = useState<Book | null>(null);

  const filteredBooks = useMemo(() => {
    const q = search.trim().toLowerCase();
    return db.books
      .filter((b) => (isAdmin && showArchived ? true : !b.isArchived))
      .filter((b) => category === 'All' || b.category === category)
      .filter((b) => {
        if (!q) return true;
        const bookCopies = db.copies.filter((c) => c.bookId === b.id);
        return (
          b.title.toLowerCase().includes(q) ||
          b.author.toLowerCase().includes(q) ||
          b.isbn.toLowerCase().includes(q) ||
          b.category.toLowerCase().includes(q) ||
          bookCopies.some((c) => c.accessionNo.toLowerCase().includes(q))
        );
      })
      .sort((a, b) => a.title.localeCompare(b.title));
  }, [db.books, db.copies, isAdmin, showArchived, category, search]);

  const activeBook = useMemo(
    () => db.books.find((b) => b.id === activeBookId) ?? null,
    [db.books, activeBookId],
  );
  const activeBookCopies = useMemo(
    () =>
      db.copies
        .filter((c) => c.bookId === activeBookId)
        .sort((a, b) => a.accessionNo.localeCompare(b.accessionNo)),
    [db.copies, activeBookId],
  );

  const openAdd = () => {
    setEditingBook(null);
    setFormError('');
    setFTitle('');
    setFAuthor('');
    setFIsbn('');
    setFCategory(BOOK_CATEGORIES[0]);
    setFPublisher('');
    setFEdition('1st Edition');
    setFPrice('');
    setFShelf('Block A · Rack 1 · Row 1');
    setFDesc('');
    setFInitialCopies('2');
    setBookModalOpen(true);
  };

  const openEdit = (bk: Book) => {
    setEditingBook(bk);
    setFormError('');
    setFTitle(bk.title);
    setFAuthor(bk.author);
    setFIsbn(bk.isbn);
    setFCategory(bk.category);
    setFPublisher(bk.publisher);
    setFEdition(bk.edition);
    setFPrice(String(bk.price));
    setFShelf(bk.shelfLocation);
    setFDesc(bk.description);
    setBookModalOpen(true);
  };

  const handleSaveBook = (e: React.FormEvent) => {
    e.preventDefault();
    setFormError('');
    const res = saveBook({
      id: editingBook?.id,
      title: fTitle,
      author: fAuthor,
      isbn: fIsbn,
      category: fCategory,
      publisher: fPublisher,
      edition: fEdition,
      price: Number(fPrice),
      shelfLocation: fShelf,
      description: fDesc,
      initialCopies: editingBook ? undefined : Number(fInitialCopies || 1),
    });
    if (!res.ok) {
      setFormError(res.message);
      return;
    }
    setBookModalOpen(false);
  };

  const handleAddCopy = (e: React.FormEvent) => {
    e.preventDefault();
    setCopyError('');
    if (!activeBook) return;
    const res = addCopy(activeBook.id, newAccNo, newShelfOverride, newCopyNotes);
    if (!res.ok) {
      setCopyError(res.message);
      return;
    }
    setNewAccNo('');
    setNewShelfOverride('');
    setNewCopyNotes('');
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Books & Physical Copies"
        subtitle="Browse titles and inspect every physical copy separately by unique accession number."
        actions={
          isAdmin && (
            <button type="button" onClick={openAdd} className={btnPrimaryCls}>
              <Plus className="w-4 h-4" />
              Add Book
            </button>
          )
        }
      />

      <div className="flex flex-wrap items-center gap-3">
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search title, author, ISBN, or accession no..."
          className={`${inputCls} max-w-sm`}
        />
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className={`${inputCls} w-auto min-w-[180px]`}
        >
          <option value="All">All Categories</option>
          {BOOK_CATEGORIES.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
        {isAdmin && (
          <label className="inline-flex items-center gap-2 text-sm text-slate-600 dark:text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={showArchived}
              onChange={(e) => setShowArchived(e.target.checked)}
              className="rounded border-slate-300"
            />
            Show archived
          </label>
        )}
      </div>

      <div className={`${cardCls} overflow-x-auto`}>
        {filteredBooks.length === 0 ? (
          <EmptyState message="No matching books found." detail="Try clearing your search or category filter." />
        ) : (
          <table className="w-full border-collapse">
            <thead>
              <tr>
                <th className={thCls}>Title / Author / Edition</th>
                <th className={thCls}>ISBN</th>
                <th className={thCls}>Category</th>
                <th className={thCls}>Shelf Location</th>
                <th className={`${thCls} text-right`}>Price</th>
                <th className={`${thCls} text-right`}>Copies</th>
                <th className={`${thCls} text-right`}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredBooks.map((bk) => {
                const copies = db.copies.filter((c) => c.bookId === bk.id);
                const avail = copies.filter((c) => c.status === 'available').length;
                return (
                  <tr key={bk.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className={tdCls}>
                      <div className="font-semibold text-slate-900 dark:text-slate-100">
                        {bk.title}
                        {bk.isArchived && (
                          <span className="ml-2 text-xs font-normal text-slate-400">· Archived</span>
                        )}
                      </div>
                      <div className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                        {bk.author} · {bk.edition} · {bk.publisher}
                      </div>
                    </td>
                    <td className={`${tdCls} font-mono tabular-nums text-xs whitespace-nowrap`}>
                      {bk.isbn}
                    </td>
                    <td className={`${tdCls} text-xs text-slate-600 dark:text-slate-300 whitespace-nowrap`}>
                      {bk.category}
                    </td>
                    <td className={`${tdCls} text-xs text-slate-500 dark:text-slate-400 whitespace-nowrap`}>
                      {bk.shelfLocation}
                    </td>
                    <td className={`${tdCls} text-right font-mono tabular-nums text-xs whitespace-nowrap`}>
                      {formatRs(bk.price)}
                    </td>
                    <td className={`${tdCls} text-right font-mono tabular-nums text-xs font-semibold whitespace-nowrap`}>
                      <span
                        className={
                          avail > 0
                            ? 'text-emerald-700 dark:text-emerald-400'
                            : 'text-red-700 dark:text-red-400'
                        }
                      >
                        {avail} / {copies.length} avail
                      </span>
                    </td>
                    <td className={`${tdCls} text-right`}>
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => {
                            setActiveBookId(bk.id);
                            setCopyError('');
                          }}
                          className="rounded-md border border-slate-300 dark:border-slate-700 px-2.5 py-1 text-xs font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer whitespace-nowrap"
                        >
                          Copies ({copies.length})
                        </button>
                        {isAdmin && (
                          <>
                            <button
                              type="button"
                              onClick={() => openEdit(bk)}
                              className="rounded-md border border-slate-300 dark:border-slate-700 px-2.5 py-1 text-xs font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
                            >
                              Edit
                            </button>
                            {!bk.isArchived && (
                              <button
                                type="button"
                                onClick={() => setArchiveTarget(bk)}
                                className="rounded-md px-2 py-1 text-xs font-medium text-red-700 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/50 cursor-pointer"
                              >
                                Archive
                              </button>
                            )}
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      {/* Add / Edit Book Modal */}
      <Modal
        open={bookModalOpen}
        title={editingBook ? 'Edit Book Title' : 'Add New Book Title'}
        onClose={() => setBookModalOpen(false)}
      >
        <form onSubmit={handleSaveBook} className="space-y-4">
          {formError && (
            <div className="rounded-lg border border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950/60 px-3 py-2 text-sm text-red-700 dark:text-red-300">
              {formError}
            </div>
          )}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field label="Title *">
              <input value={fTitle} onChange={(e) => setFTitle(e.target.value)} className={inputCls} />
            </Field>
            <Field label="Author *">
              <input value={fAuthor} onChange={(e) => setFAuthor(e.target.value)} className={inputCls} />
            </Field>
            <Field label="ISBN *">
              <input value={fIsbn} onChange={(e) => setFIsbn(e.target.value)} className={inputCls} />
            </Field>
            <Field label="Category">
              <select value={fCategory} onChange={(e) => setFCategory(e.target.value)} className={inputCls}>
                {BOOK_CATEGORIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Publisher">
              <input value={fPublisher} onChange={(e) => setFPublisher(e.target.value)} className={inputCls} />
            </Field>
            <Field label="Edition">
              <input value={fEdition} onChange={(e) => setFEdition(e.target.value)} className={inputCls} />
            </Field>
            <Field label="Price (Rs.) *">
              <input
                type="number"
                min="0"
                step="0.01"
                value={fPrice}
                onChange={(e) => setFPrice(e.target.value)}
                className={inputCls}
              />
            </Field>
            <Field label="Shelf Location">
              <input value={fShelf} onChange={(e) => setFShelf(e.target.value)} className={inputCls} />
            </Field>
          </div>
          {!editingBook && (
            <Field label="Initial Physical Copies (auto-numbered ACC-...)">
              <input
                type="number"
                min="1"
                max="50"
                value={fInitialCopies}
                onChange={(e) => setFInitialCopies(e.target.value)}
                className={inputCls}
              />
            </Field>
          )}
          <Field label="Description / Notes">
            <textarea
              rows={2}
              value={fDesc}
              onChange={(e) => setFDesc(e.target.value)}
              className={inputCls}
            />
          </Field>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setBookModalOpen(false)} className={btnSecondaryCls}>
              Cancel
            </button>
            <button type="submit" className={btnPrimaryCls}>
              Save Book
            </button>
          </div>
        </form>
      </Modal>

      {/* Physical Copies Modal */}
      <Modal
        open={Boolean(activeBook)}
        title={`Physical Copies — ${activeBook?.title ?? ''}`}
        onClose={() => setActiveBookId(null)}
        maxWidth="max-w-3xl"
      >
        <div className="space-y-5">
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Every physical copy is tracked individually with a unique accession number, condition, and live status.
          </p>
          <div className={`${cardCls} overflow-x-auto`}>
            <table className="w-full border-collapse">
              <thead>
                <tr>
                  <th className={thCls}>Accession No.</th>
                  <th className={thCls}>Status</th>
                  <th className={thCls}>Condition</th>
                  <th className={thCls}>Shelf</th>
                  <th className={thCls}>Acquired</th>
                  <th className={`${thCls} text-right`}>Action</th>
                </tr>
              </thead>
              <tbody>
                {activeBookCopies.map((cp) => (
                  <tr key={cp.id}>
                    <td className={`${tdCls} font-mono tabular-nums font-semibold text-xs whitespace-nowrap`}>
                      {cp.accessionNo}
                    </td>
                    <td className={tdCls}>
                      <StatusText value={cp.status} />
                    </td>
                    <td className={tdCls}>
                      <StatusText value={cp.condition} />
                    </td>
                    <td className={`${tdCls} text-xs text-slate-500 dark:text-slate-400 whitespace-nowrap`}>
                      {cp.shelfOverride || activeBook?.shelfLocation}
                    </td>
                    <td className={`${tdCls} font-mono tabular-nums text-xs text-slate-500 dark:text-slate-400 whitespace-nowrap`}>
                      {cp.acquiredAt}
                    </td>
                    <td className={`${tdCls} text-right`}>
                      {isAdmin && cp.status === 'damaged' ? (
                        <button
                          type="button"
                          onClick={() => markCopyRepaired(cp.id)}
                          className="rounded-md border border-slate-300 dark:border-slate-700 px-2 py-1 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
                        >
                          Mark Repaired
                        </button>
                      ) : (
                        <span className="text-xs text-slate-400">—</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {isAdmin && (
            <form
              onSubmit={handleAddCopy}
              className="pt-4 border-t border-slate-200 dark:border-slate-800 space-y-3"
            >
              <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                Register Additional Physical Copy
              </h3>
              {copyError && (
                <p className="text-xs text-red-600 dark:text-red-400">{copyError}</p>
              )}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <Field label="Accession No. *">
                  <input
                    value={newAccNo}
                    onChange={(e) => setNewAccNo(e.target.value)}
                    placeholder="ACC-2026-00201"
                    className={inputCls}
                  />
                </Field>
                <Field label="Shelf Override">
                  <input
                    value={newShelfOverride}
                    onChange={(e) => setNewShelfOverride(e.target.value)}
                    placeholder="Optional"
                    className={inputCls}
                  />
                </Field>
                <Field label="Notes">
                  <input
                    value={newCopyNotes}
                    onChange={(e) => setNewCopyNotes(e.target.value)}
                    placeholder="Binding / edition note"
                    className={inputCls}
                  />
                </Field>
              </div>
              <button type="submit" className={btnPrimaryCls}>
                Add Physical Copy
              </button>
            </form>
          )}
        </div>
      </Modal>

      <ConfirmDialog
        open={Boolean(archiveTarget)}
        title="Archive Book Title"
        description={`Archive '${archiveTarget?.title ?? ''}'? It will be hidden from new issues while preserving all historical borrowing and fine records.`}
        confirmLabel="Confirm Archive"
        danger
        onCancel={() => setArchiveTarget(null)}
        onConfirm={() => {
          if (archiveTarget) archiveBook(archiveTarget.id);
          setArchiveTarget(null);
        }}
      />
    </div>
  );
}
