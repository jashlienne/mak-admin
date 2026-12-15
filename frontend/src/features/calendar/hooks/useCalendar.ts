"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { ActivityLogRepository } from "../api/ActivityLogRepository";
import { ApiClient, ApiError } from "../api/ApiClient";
import { EventRepository } from "../api/EventRepository";
import type { ActivityLog } from "../domain/ActivityLog";
import type { CalendarEvent, EventInput } from "../domain/CalendarEvent";
import { CalendarPeriod, type PeriodMode } from "../domain/CalendarPeriod";
import { CurrentUser, type CurrentUserDto } from "../domain/CurrentUser";

const client = new ApiClient();
const eventRepository = new EventRepository(client);
const logRepository = new ActivityLogRepository(client);

export function useCalendar(mode: PeriodMode) {
  const [anchor, setAnchor] = useState(() => new Date());
  const period = useMemo(() => new CalendarPeriod(mode, anchor), [mode, anchor]);
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [logs, setLogs] = useState<ActivityLog[]>([]);
  const [user, setUser] = useState(CurrentUser.anonymous);
  const [error, setError] = useState<ApiError | null>(null);
  const [version, setVersion] = useState(0);
  const [loading, setLoading] = useState(true);

  const reload = useCallback(() => setVersion((v) => v + 1), []);

  useEffect(() => {
    let stale = false; // ignore replies for a period the user already left
    const { start, end } = period.range;
    setLoading(true);
    Promise.all([
      client.get<CurrentUserDto>("/me"),
      eventRepository.listBetween(start, end),
      logRepository.list(),
    ])
      .then(([me, nextEvents, nextLogs]) => {
        if (stale) return;
        setUser(CurrentUser.fromDto(me));
        setEvents(nextEvents);
        setLogs(nextLogs);
        setError(null);
      })
      .catch((reason) => {
        if (!stale) setError(reason instanceof ApiError ? reason : new ApiError(0, "Cannot reach the server."));
      })
      .finally(() => {
        if (!stale) setLoading(false);
      });
    return () => {
      stale = true;
    };
  }, [period, version]);

  const save = async (input: EventInput, id?: number) => {
    await eventRepository.save(input, id);
    reload();
  };

  const remove = async (id: number) => {
    await eventRepository.remove(id);
    reload();
  };

  return { period, setAnchor, events, logs, user, error, loading, reload, save, remove };
}