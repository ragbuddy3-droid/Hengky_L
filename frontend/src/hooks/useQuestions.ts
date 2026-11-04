'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { questionsApi } from '@/lib/api/questions';
import { queryKeys } from '@/lib/query-keys';

/** Daftar soal, opsional per sesi. */
export function useQuestions(sessionId?: string) {
  return useQuery({
    queryKey: queryKeys.questions(sessionId),
    queryFn: () => questionsApi.list(sessionId),
  });
}

export function useQuestion(id: string) {
  return useQuery({
    queryKey: queryKeys.question(id),
    queryFn: () => questionsApi.get(id),
  });
}

export function useDeleteQuestions() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: questionsApi.removeMany,
    // ['questions'] mencakup daftar per sesi dan detail soal
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['questions'] });
      queryClient.invalidateQueries({ queryKey: queryKeys.sessions }); // affected chats get a renumbering notice
    },
  });
}
