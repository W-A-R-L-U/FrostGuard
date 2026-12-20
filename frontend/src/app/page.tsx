
"use client";

import { useEffect, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL;

type Analysis = {
  scheduled_transfer_gap_minutes: number;
  required_transfer_minutes: number;
  reported_delay_minutes: number;
  nominal_margin_minutes: number;
  uncertainty_buffer_minutes: number;
  conservative_margin_minutes: number;
  risk_level: string;
  connection_status: string;
  data_confidence_percent: number;
  recommendation: string;
};

type AlternativeTrain = {
  train_number: string;
  train_name: string;
  origin: string;
  destination: string;
  departure_time: string;
  arrival_time: string;
};

type ProtectionResult = {
  analysis: Analysis;
  alternative_search_status: string;
  alternatives: {
    origin: string;
    destination: string;
    ready_time: string;
    alternatives: AlternativeTrain[];
    candidates_checked: number;
    prefiltered_count: number;
    ranking_complete: boolean;
  } | null;
  message: string;
  live_train_status: {
    train_number: string;
    train_name: string;
    status: string;
    is_live: boolean;
    tracking_mode: string;
    delay_minutes: number;
    current_location: {
      stationName?: string;
    } | null;
    next_halt: {
      stationName?: string;
    } | null;
  } | null;
  interchange_station_delay: number | null;
  live_data_freshness_seconds: number | null;
};

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

function localDateTime(offsetMinutes: number) {
  const date = new Date(Date.now() + offsetMinutes * 60000);
  const pad = (n: number) => String(n).padStart(2, "0");

  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function toLocalDateTime(value: string) {
  const date = new Date(value);
  const offset = date.getTimezoneOffset();

  return new Date(date.getTime() - offset * 60000)
    .toISOString()
    .slice(0, 16);
}

export default function Home() {
  const [firstTrainNumber, setFirstTrainNumber] = useState("17243");
  const [connectingTrainNumber, setConnectingTrainNumber] = useState("");

  const [origin, setOrigin] = useState("BZA");
  const [destination, setDestination] = useState("RJY");

  const [arrival, setArrival] = useState("");
  const [departure, setDeparture] = useState("");

  const [firstTrainName, setFirstTrainName] = useState("");
  const [connectingTrainName, setConnectingTrainName] = useState("");

  const [transfer, setTransfer] = useState(8);
  const [delay, setDelay] = useState(12);

  const [scheduleLoading, setScheduleLoading] = useState(false);
  const [scheduleMessage, setScheduleMessage] = useState("");
  const [scheduleError, setScheduleError] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [protection, setProtection] = useState<ProtectionResult | null>(null);

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState("");

  useEffect(() => {
    setArrival(localDateTime(60));
    setDeparture(localDateTime(85));
  }, []);

  async function fetchTrainSchedule() {
    if (
      !firstTrainNumber.trim() ||
      !connectingTrainNumber.trim() ||
      !origin.trim()
    ) {
      setScheduleError(
        "Enter both train numbers and the interchange station."
      );
      return;
    }

    setScheduleLoading(true);
    setScheduleError("");
    setScheduleMessage("");

    try {
      const fetchSchedule = async (trainNumber: string) => {
        const response = await fetch(
          `${API_URL}/api/v1/connections/train-schedule/${encodeURIComponent(trainNumber.trim())}?station_code=${encodeURIComponent(origin.trim())}`
        );

        const data = await response.json();

        if (!response.ok) {
          throw new Error(
            data.detail || `Schedule lookup failed for ${trainNumber}.`
          );
        }

        return data;
      };

      const [first, connecting] = await Promise.all([
        fetchSchedule(firstTrainNumber),
        fetchSchedule(connectingTrainNumber),
      ]);

      if (!first.scheduled_arrival) {
        throw new Error("First train arrival time is unavailable.");
      }

      if (!connecting.scheduled_departure) {
        throw new Error("Connecting train departure time is unavailable.");
      }

      setArrival(toLocalDateTime(first.scheduled_arrival));
      setDeparture(toLocalDateTime(connecting.scheduled_departure));

      setFirstTrainName(first.train_name);
      setConnectingTrainName(connecting.train_name);

      setScheduleMessage(
        "Both schedules loaded. You can edit the timings below."
      );
    } catch (err) {
      setScheduleError(
        err instanceof Error ? err.message : "Schedule lookup failed."
      );
    } finally {
      setScheduleLoading(false);
    }
  }

  async function sendMessage(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();

    const question = chatInput.trim();
    if (!question || chatLoading) return;

    setMessages((previous) => [
      ...previous,
      { role: "user", content: question },
    ]);

    setChatInput("");
    setChatLoading(true);
    setChatError("");

    try {
      const response = await fetch(`${API_URL}/api/v1/agent/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: question,
          context: {
            protection: protection,
            train_numbers: [firstTrainNumber, connectingTrainNumber],
            interchange: origin,
            destination,
          },
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to contact FrostGuard AI.");
      }

      setMessages((previous) => [
        ...previous,
        { role: "assistant", content: data.response },
      ]);
    } catch (err) {
      setChatError(
        err instanceof Error ? err.message : "Something went wrong."
      );
    } finally {
      setChatLoading(false);
    }
  }

  async function analyzeConnection(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();

    setLoading(true);
    setError("");
    setProtection(null);

    try {
      const response = await fetch(
        `${API_URL}/api/v1/connections/protect`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            first_train_arrival: new Date(arrival).toISOString(),
            second_train_departure: new Date(departure).toISOString(),
            minimum_transfer_minutes: Number(transfer),
            reported_delay_minutes: Number(delay),
            update_age_minutes: 25,
            source_reliability: 0.7,
            first_train_number: firstTrainNumber.trim() || null,
            origin: origin.trim().toUpperCase(),
            destination: destination.trim().toUpperCase(),
            alternative_limit: 5,
            search_days: 3,
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail
            ? JSON.stringify(data.detail)
            : "Unable to analyse connection."
        );
      }

      setProtection(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Something went wrong."
      );
    } finally {
      setLoading(false);
    }
  }

  const analysis = protection?.analysis;

  const riskColor =
    analysis?.risk_level === "LOW"
      ? "text-emerald-400"
      : analysis?.risk_level === "MODERATE"
      ? "text-yellow-400"
      : "text-red-400";

  const isActuallyLive =
    protection?.live_train_status?.is_live === true &&
    protection.live_train_status.status === "running" &&
    protection.live_train_status.tracking_mode !== "none" &&
    protection.live_data_freshness_seconds !== null &&
    protection.live_data_freshness_seconds <= 300;
  return (
    <main className="min-h-screen bg-[#090e17] text-white">
      <header className="border-b border-white/10 bg-[#0d1421]">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">
              <span className="text-cyan-400">Frost</span>Guard
            </h1>
            <p className="text-xs text-slate-400">
              Intelligent train connection protection
            </p>
          </div>

          <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs text-emerald-400">
            Backend connected
          </span>
        </div>
      </header>

      <div className="mx-auto grid max-w-6xl gap-8 px-6 py-10 lg:grid-cols-2">
        <section>
          <div className="mb-7">
            <p className="mb-2 text-sm font-medium text-cyan-400">
              JOURNEY PLANNER
            </p>
            <h2 className="text-3xl font-bold">
              Protect your connection
            </h2>
            <p className="mt-2 text-sm text-slate-400">
              Enter your trains and stations, load their schedules,
              and check whether you can make your connection.
            </p>
          </div>

          <form
            onSubmit={analyzeConnection}
            className="space-y-6 rounded-2xl border border-white/10 bg-[#111a29] p-6"
          >
            {/* Train numbers */}
            <div>
              <h3 className="mb-3 font-semibold text-cyan-400">
                1. Train details
              </h3>

              <div className="space-y-4">
                <div>
                  <label className="mb-2 block text-sm text-slate-300">
                    First train number
                  </label>
                  <input
                    required
                    value={firstTrainNumber}
                    onChange={(e) => setFirstTrainNumber(e.target.value)}
                    placeholder="e.g. 17243"
                    className="w-full rounded-lg border border-white/10 bg-[#090e17] px-4 py-3 text-sm outline-none focus:border-cyan-400"
                  />
                </div>

                <div>
                  <label className="mb-2 block text-sm text-slate-300">
                    Connecting train number
                  </label>
                  <input
                    required
                    value={connectingTrainNumber}
                    onChange={(e) => setConnectingTrainNumber(e.target.value)}
                    placeholder="Enter connecting train number"
                    className="w-full rounded-lg border border-white/10 bg-[#090e17] px-4 py-3 text-sm outline-none focus:border-cyan-400"
                  />
                </div>
              </div>
            </div>

            <div className="border-t border-white/10 pt-5">
              <h3 className="mb-3 font-semibold text-cyan-400">
                2. Journey stations
              </h3>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="mb-2 block text-sm text-slate-300">
                    Interchange station
                  </label>
                  <input
                    required
                    maxLength={5}
                    value={origin}
                    onChange={(e) => setOrigin(e.target.value.toUpperCase())}
                    placeholder="BZA"
                    className="w-full rounded-lg border border-white/10 bg-[#090e17] px-4 py-3 text-sm uppercase outline-none focus:border-cyan-400"
                  />
                  <p className="mt-1 text-xs text-slate-500">
                    Where you change trains
                  </p>
                </div>

                <div>
                  <label className="mb-2 block text-sm text-slate-300">
                    Final destination
                  </label>
                  <input
                    required
                    maxLength={5}
                    value={destination}
                    onChange={(e) => setDestination(e.target.value.toUpperCase())}
                    placeholder="RJY"
                    className="w-full rounded-lg border border-white/10 bg-[#090e17] px-4 py-3 text-sm uppercase outline-none focus:border-cyan-400"
                  />
                </div>
              </div>
            </div>

            <div className="border-t border-white/10 pt-5">
              <h3 className="mb-3 font-semibold text-cyan-400">
                3. Train schedules
              </h3>

              <button
                type="button"
                onClick={fetchTrainSchedule}
                disabled={scheduleLoading}
                className="w-full rounded-lg border border-cyan-500 px-4 py-3 text-sm font-semibold text-cyan-400 transition hover:bg-cyan-500/10 disabled:opacity-50"
              >
                {scheduleLoading
                  ? "Loading both schedules..."
                  : "Load both train schedules"}
              </button>

              {scheduleMessage && (
                <p className="mt-3 text-sm text-emerald-400">
                  {scheduleMessage}
                </p>
              )}

              {scheduleError && (
                <p className="mt-3 text-sm text-red-400">
                  {scheduleError}
                </p>
              )}

              {firstTrainName && (
                <p className="mt-3 text-xs text-slate-400">
                  First train: {firstTrainName}
                </p>
              )}

              {connectingTrainName && (
                <p className="mt-1 text-xs text-slate-400">
                  Connecting train: {connectingTrainName}
                </p>
              )}
            </div>

            <div className="border-t border-white/10 pt-5">
              <h3 className="mb-3 font-semibold text-cyan-400">
                4. Review and edit timings
              </h3>

              <div className="space-y-4">
                <div>
                  <label className="mb-2 block text-sm text-slate-300">
                    First train arrival at {origin}
                  </label>
                  <input
                    required
                    type="datetime-local"
                    value={arrival}
                    onChange={(e) => setArrival(e.target.value)}
                    className="w-full rounded-lg border border-white/10 bg-[#090e17] px-4 py-3 text-sm outline-none focus:border-cyan-400"
                  />
                </div>

                <div>
                  <label className="mb-2 block text-sm text-slate-300">
                    Connecting train departure from {origin}
                  </label>
                  <input
                    required
                    type="datetime-local"
                    value={departure}
                    onChange={(e) => setDeparture(e.target.value)}
                    className="w-full rounded-lg border border-white/10 bg-[#090e17] px-4 py-3 text-sm outline-none focus:border-cyan-400"
                  />
                </div>
              </div>
            </div>

            <div className="border-t border-white/10 pt-5">
              <h3 className="mb-3 font-semibold text-cyan-400">
                5. Transfer settings
              </h3>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="mb-2 block text-sm text-slate-300">
                    Minimum transfer (min)
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="180"
                    required
                    value={transfer}
                    onChange={(e) => setTransfer(Number(e.target.value))}
                    className="w-full rounded-lg border border-white/10 bg-[#090e17] px-4 py-3 text-sm outline-none focus:border-cyan-400"
                  />
                </div>

                <div>
                  <label className="mb-2 block text-sm text-slate-300">
                    Fallback delay (min)
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="1440"
                    required
                    value={delay}
                    onChange={(e) => setDelay(Number(e.target.value))}
                    className="w-full rounded-lg border border-white/10 bg-[#090e17] px-4 py-3 text-sm outline-none focus:border-cyan-400"
                  />
                </div>
              </div>
              <p className="mt-2 text-xs text-slate-500">
                Live interchange delay is used when available. Otherwise,
                the fallback delay is used.
              </p>
            </div>

            <button
              type="submit"
              disabled={loading || !arrival || !departure}
              className="w-full rounded-lg bg-cyan-500 px-5 py-3 font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {loading ? "Analyzing connection..." : "Analyze connection"}
            </button>

            {error && (
              <p className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-300">
                {error}
              </p>
            )}
          </form>
        </section>

        {/* Results */}
        <section>
          <div className="mb-7">
            <p className="mb-2 text-sm font-medium text-cyan-400">
              RISK INTELLIGENCE
            </p>
            <h2 className="text-3xl font-bold">
              Connection assessment
            </h2>
            <p className="mt-2 text-sm text-slate-400">
              Risk assessment and alternative train recommendations.
            </p>
          </div>

          {!protection ? (
            <div className="flex min-h-[360px] flex-col items-center justify-center rounded-2xl border border-dashed border-white/15 bg-[#111a29] p-8 text-center">
              <div className="mb-4 text-5xl text-cyan-400">◈</div>
              <h3 className="text-lg font-semibold">
                Awaiting journey data
              </h3>
              <p className="mt-2 max-w-xs text-sm text-slate-400">
                Load your train schedules and analyse your connection
                to see the results here.
              </p>
            </div>
          ) : (
            <div className="space-y-5">
              <div className="rounded-2xl border border-white/10 bg-[#111a29] p-6">
                <p className="text-sm text-slate-400">
                  Connection risk
                </p>
                <h3 className={`mt-2 text-4xl font-bold ${riskColor}`}>
                  {analysis?.risk_level}
                </h3>
                <p className="mt-2 text-sm text-slate-300">
                  {analysis?.connection_status.replaceAll("_", " ")}
                </p>
                <div className="mt-5 border-t border-white/10 pt-4">
                  <p className="text-sm leading-6 text-slate-300">
                    {analysis?.recommendation}
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <Metric
                  label="Conservative margin"
                  value={`${analysis?.conservative_margin_minutes} min`}
                />
                <Metric
                  label="Nominal margin"
                  value={`${analysis?.nominal_margin_minutes} min`}
                />
                <Metric
                  label="Transfer gap"
                  value={`${analysis?.scheduled_transfer_gap_minutes} min`}
                />
                <Metric
                  label="Uncertainty buffer"
                  value={`${analysis?.uncertainty_buffer_minutes} min`}
                />
              </div>

              {/* Live train status */}
              
              {protection.live_train_status && (
                <div className="rounded-2xl border border-white/10 bg-[#111a29] p-5">
                  <div className="mb-4 flex items-center justify-between">
                    <h3 className="font-semibold">
                      First train tracking
                    </h3>
                    <span
                      className={`rounded-full px-3 py-1 text-xs ${
                        isActuallyLive
                          ? "bg-emerald-500/10 text-emerald-400"
                          : "bg-amber-500/10 text-amber-400"
                      }`}
                    >
                      {isActuallyLive ? "LIVE" : "LAST REPORTED INFORMATION"}
                    </span>
                  </div>

                  <p className="font-medium">
                    {protection.live_train_status.train_name}
                    {" "}({protection.live_train_status.train_number})
                  </p>

                  <div className="mt-4 grid grid-cols-2 gap-4 text-sm">
                    <Metric
                      label="Train status"
                      value={protection.live_train_status.status}
                    />
                    <Metric
                      label="Train-wide delay"
                      value={
                        isActuallyLive
                          ? `${protection.live_train_status.delay_minutes} min`
                          : "Unavailable"
                      }
                    />
                    <Metric
                      label="Interchange delay"
                      value={
                        protection?.interchange_station_delay != null
                          ? `${protection.interchange_station_delay} min`
                          : "Unavailable"
                      }
                    />
                    <Metric
                      label="Data freshness"
                      value={`${protection.live_data_freshness_seconds ?? "Unavailable"} sec`}
                    />
                  </div>

                  <p className="mt-3 text-xs text-slate-400">
                    Current location:{" "}
                    {protection.live_train_status.current_location?.stationName || "Unavailable"}
                  </p>
                  <p className="mt-1 text-xs text-slate-400">
                    Next halt:{" "}
                    {protection.live_train_status.next_halt?.stationName || "Unavailable"}
                  </p>
                  <p className="mt-3 text-xs text-slate-500">
                    Source: RailRadar · Tracking mode:{" "}
                    {protection.live_train_status.tracking_mode}
                  </p>
                </div>
              )}

              {/* Alternative trains */}
              <div className="rounded-2xl border border-white/10 bg-[#111a29] p-5">
                <div className="mb-3 flex items-center justify-between">
                  <h3 className="font-semibold">
                    Alternative trains
                  </h3>
                  <span className="text-xs text-cyan-400">
                    {protection.alternative_search_status}
                  </span>
                </div>

                <p className="mb-4 text-sm text-slate-400">
                  {protection.message}
                </p>

                {protection.alternatives ? (
                  <>
                    <p className="mb-3 text-xs text-slate-500">
                      {protection.alternatives.origin} →{" "}
                      {protection.alternatives.destination}
                      {" · "}
                      Checked {protection.alternatives.candidates_checked} trains
                      from {protection.alternatives.prefiltered_count} candidates.
                    </p>

                    {protection.alternatives.alternatives.length > 0 ? (
                      <div className="space-y-3">
                        {protection.alternatives.alternatives.map((train) => (
                          <div
                            key={`${train.train_number}-${train.departure_time}`}
                            className="rounded-xl border border-white/10 bg-[#090e17] p-4"
                          >
                            <div className="flex items-center justify-between gap-3">
                              <h4 className="font-semibold">
                                {train.train_name}
                              </h4>
                              <span className="text-xs text-cyan-400">
                                #{train.train_number}
                              </span>
                            </div>

                            <div className="mt-3 grid grid-cols-2 gap-3">
                              <div>
                                <p className="text-xs text-slate-400">
                                  Departure
                                </p>
                                <p className="mt-1 text-sm font-medium">
                                  {new Date(train.departure_time).toLocaleString()}
                                </p>
                                <p className="text-xs text-slate-500">
                                  {train.origin}
                                </p>
                              </div>

                              <div>
                                <p className="text-xs text-slate-400">
                                  Arrival
                                </p>
                                <p className="mt-1 text-sm font-medium">
                                  {new Date(train.arrival_time).toLocaleString()}
                                </p>
                                <p className="text-xs text-slate-500">
                                  {train.destination}
                                </p>
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-sm text-slate-400">
                        No verified alternative services were found.
                      </p>
                    )}

                    <p className="mt-4 text-xs text-slate-500">
                      Timetable data from NTES through an unofficial
                      client integration. This does not confirm seat
                      availability or reservation availability.
                    </p>
                  </>
                ) : (
                  <p className="text-sm text-slate-400">
                    Alternative search was not required for this connection.
                  </p>
                )}
              </div>
            </div>
          )}
        </section>
      </div>
      <section className="mx-auto max-w-6xl px-6 pb-10">
        <div className="rounded-2xl border border-white/10 bg-[#111a29] p-6">
          <div className="mb-5">
            <p className="text-sm font-medium text-cyan-400">
              AI ASSISTANT
            </p>
            <h2 className="mt-1 text-2xl font-bold">
              Ask FrostGuard AI
            </h2>
            <p className="mt-2 text-sm text-slate-400">
              Powered by Strands Agents and local Ollama.
              Ask about connection risks, train delays and alternatives.
            </p>
          </div>

          <div className="mb-4 min-h-28 max-h-80 space-y-3 overflow-y-auto rounded-xl bg-[#090e17] p-4">
            {messages.length === 0 && (
              <p className="py-6 text-center text-sm text-slate-500">
                Ask FrostGuard AI a question about your journey.
              </p>
            )}

            {messages.map((message, index) => (
              <div
                key={index}
                className={`flex ${
                  message.role === "user" ? "justify-end" : "justify-start"
                }`}
              >
                <div
                  className={`max-w-[85%] whitespace-pre-wrap rounded-xl px-4 py-3 text-sm leading-6 ${
                    message.role === "user"
                      ? "bg-cyan-500 text-slate-950"
                      : "border border-white/10 bg-[#172235] text-slate-200"
                  }`}
                >
                  {message.content}
                </div>
              </div>
            ))}

            {chatLoading && (
              <p className="text-sm text-cyan-400">
                FrostGuard AI is thinking...
              </p>
            )}
          </div>

          {chatError && (
            <p className="mb-3 text-sm text-red-400">{chatError}</p>
          )}

          <form onSubmit={sendMessage} className="flex gap-3">
            <input
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              placeholder="Ask about your connection..."
              maxLength={2000}
              disabled={chatLoading}
              className="min-w-0 flex-1 rounded-lg border border-white/10 bg-[#090e17] px-4 py-3 text-sm outline-none focus:border-cyan-400"
            />

            <button
              type="submit"
              disabled={chatLoading || !chatInput.trim()}
              className="rounded-lg bg-cyan-500 px-6 py-3 font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
            >
              Send
            </button>
          </form>
        </div>
      </section>
      <footer className="border-t border-white/10 px-6 py-5 text-center text-xs text-slate-500">
        FrostGuard · Connection intelligence powered by live railway
        data and deterministic risk analysis.
      </footer>
    </main>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-white/10 bg-[#090e17] p-4">
      <p className="text-xs text-slate-400">{label}</p>
      <p className="mt-2 text-lg font-semibold">{value}</p>
    </div>
  );
}
