'use client';

import { notifications } from '@mantine/notifications';
import { confirmDelete } from '@/components/common/confirmDelete';
import { useDeleteDocument } from '@/hooks/useDocuments';
import type { DocumentItem } from '@/types/document';

/** Konfirmasi + hapus dokumen, dengan notifikasi hasil. */
export function useDeleteDocumentAction(onDeleted?: () => void) {
  const deleteDocument = useDeleteDocument();

  return (doc: Pick<DocumentItem, 'id' | 'filename'>) =>
    confirmDelete({
      title: 'Hapus buku?',
      message: `"${doc.filename}" beserta seluruh potongan teks, sesi chat, dan soal yang dibuat dari buku ini (termasuk di Bank Soal) akan dihapus permanen.`,
      onConfirm: () =>
        deleteDocument.mutate(doc.id, {
          onSuccess: () => {
            notifications.show({ color: 'green', message: `"${doc.filename}" dihapus.` });
            onDeleted?.();
          },
          onError: (err) => notifications.show({ color: 'red', title: 'Gagal menghapus', message: err.message }),
        }),
    });
}
