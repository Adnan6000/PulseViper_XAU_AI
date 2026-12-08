#property strict
#property version "2.00"
#property description "PulseViper Volume Memory Recorder V2"
#property description "Research-only. Never places trades."

// PulseViper Live Volume Memory V2
// Standalone native MT5 recorder with causal snapshot verification,
// independent UTC freshness checks, complete-history validation,
// persistent watermark duplicate protection, exclusive dataset locking,
// and per-session manifest provenance.

input int InpProfileBars = 120;
input int InpBins = 64;
input int InpSampleSeconds = 1;
input int InpFlushEvery = 1;
input bool InpIncludeCurrentBar = true;
input int InpMaxCaptureDurationMs = 100;
input int InpMaxTickAgeSeconds = 180;
input int InpMaxFutureSkewSeconds = 5;
input string InpTimestampAuthority = "UNIX_UTC";
input string InpDatasetNamespace = "V2_DIAG";
input string InpSourceSha256 = "UNSET_VERIFY_OFFLINE";

#define MAX_BINS 128

double g_buy[MAX_BINS];
double g_sell[MAX_BINS];
double g_vol[MAX_BINS];

int g_file = INVALID_HANDLE;
int g_lockFile = INVALID_HANDLE;
bool g_lockAcquired = false;
string g_baseDir = "PulseViper\\VolumeMemory\\V2";
string g_filename = "";
string g_lockFilename = "";
string g_watermarkFilename = "";
string g_configFilename = "";
string g_manifestFilename = "";
string g_statsFilename = "";
string g_sessionId = "";
string g_datasetId = "";
string g_configId = "";
long g_lastCommittedTickMsc = -1;
int g_rows = 0;
int g_rowsRejected = 0;
int g_rejectDuplicate = 0;
int g_rejectFreshness = 0;
int g_rejectHistory = 0;
int g_rejectSlow = 0;
int g_rejectAmbiguous = 0;

string PackVector(const double &arr[], int count)
{
   string result = "";
   for(int i = 0; i < count; i++)
   {
      if(i > 0)
         result += "|";
      result += DoubleToString(arr[i], 5);
   }
   return result;
}

void ResetBins()
{
   ArrayInitialize(g_buy, 0.0);
   ArrayInitialize(g_sell, 0.0);
   ArrayInitialize(g_vol, 0.0);
}

string SafeSymbolName(string symbol)
{
   StringReplace(symbol, "/", "_");
   StringReplace(symbol, "\\", "_");
   StringReplace(symbol, ":", "_");
   StringReplace(symbol, ".", "_");
   StringReplace(symbol, " ", "_");
   return symbol;
}

string FormatUtcIso(datetime utcTime)
{
   string formatted = TimeToString(utcTime, TIME_DATE | TIME_SECONDS);
   StringReplace(formatted, ".", "-");
   StringReplace(formatted, " ", "T");
   return formatted + "Z";
}

string GenerateSessionId()
{
   datetime nowUtc = TimeGMT();
   string stamp = TimeToString(nowUtc, TIME_DATE | TIME_SECONDS);
   StringReplace(stamp, ".", "");
   StringReplace(stamp, ":", "");
   StringReplace(stamp, " ", "T");
   return stamp + "Z_" + IntegerToString((int)(GetMicrosecondCount() % 1000000));
}

bool ValidateGeometry(const MqlTick &tick)
{
   if(!MathIsValidNumber(tick.bid) || !MathIsValidNumber(tick.ask))
      return false;
   if(tick.bid <= 0.0 || tick.ask <= 0.0 || tick.ask < tick.bid)
      return false;
   if(tick.time_msc <= 0 || tick.time <= 0)
      return false;
   return true;
}

bool ValidateTickFreshness(const MqlTick &tick, long nowUtcSec)
{
   long tickSec = (long)(tick.time_msc / 1000);
   long ageSec = nowUtcSec - tickSec;
   if(ageSec > InpMaxTickAgeSeconds)
      return false;
   if(ageSec < -InpMaxFutureSkewSeconds)
      return false;
   return true;
}

bool ValidateRateGeometry(const MqlRates &bar)
{
   if(!MathIsValidNumber(bar.open) || !MathIsValidNumber(bar.high) ||
      !MathIsValidNumber(bar.low) || !MathIsValidNumber(bar.close))
      return false;
   if(bar.open <= 0.0 || bar.high <= 0.0 || bar.low <= 0.0 || bar.close <= 0.0)
      return false;
   double maxOC = MathMax(bar.open, bar.close);
   double minOC = MathMin(bar.open, bar.close);
   if(bar.high < MathMax(maxOC, bar.low) || bar.low > MathMin(minOC, bar.high))
      return false;
   return true;
}

bool AcquireDatasetLock()
{
   g_lockAcquired = false;
   if(FileIsExist(g_lockFilename, FILE_COMMON))
   {
      Print("PV_RECORDER_V2_LOCK_EXISTS=", g_lockFilename);
      return false;
   }
   g_lockFile = FileOpen(
      g_lockFilename,
      FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON,
      '\n'
   );
   if(g_lockFile == INVALID_HANDLE)
   {
      Print("PV_RECORDER_V2_LOCK_ERROR=", GetLastError());
      return false;
   }
   FileWriteString(g_lockFile, g_sessionId + "\n");
   FileFlush(g_lockFile);
   g_lockAcquired = true;
   return true;
}

void ReleaseDatasetLock()
{
   if(g_lockFile != INVALID_HANDLE)
   {
      FileClose(g_lockFile);
      g_lockFile = INVALID_HANDLE;
   }
   // P0.4: Only the instance that actually created the lock may remove it.
   if(g_lockAcquired && g_lockFilename != "" && FileIsExist(g_lockFilename, FILE_COMMON))
      FileDelete(g_lockFilename, FILE_COMMON);
   g_lockAcquired = false;
}

bool RecoverWatermark(long &outWatermark)
{
   outWatermark = -1;
   if(!FileIsExist(g_watermarkFilename, FILE_COMMON))
      return true;
   int wm = FileOpen(g_watermarkFilename, FILE_READ | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(wm == INVALID_HANDLE)
      return false;
   string line = FileReadString(wm);
   FileClose(wm);
   StringTrimLeft(line);
   StringTrimRight(line);
   if(StringLen(line) == 0)
      return false;
   for(int i = 0; i < StringLen(line); i++)
   {
      ushort ch = StringGetCharacter(line, i);
      if(ch < '0' || ch > '9')
         return false;
   }
   long val = StringToInteger(line);
   if(val <= 0)
      return false;
   outWatermark = val;
   return true;
}

bool ReadCsvTailTickMsc(long &outTailTickMsc)
{
   outTailTickMsc = -1;
   if(!FileIsExist(g_filename, FILE_COMMON))
      return true;
   int h = FileOpen(g_filename, FILE_READ | FILE_BIN | FILE_COMMON | FILE_SHARE_READ);
   if(h == INVALID_HANDLE)
      return false;
   ulong sz = FileSize(h);
   if(sz == 0)
   {
      FileClose(h);
      return true;
   }
   ulong readStart = (sz > 8192) ? (sz - 8192) : 0;
   FileSeek(h, (long)readStart, SEEK_SET);
   uchar buf[];
   uint n = FileReadArray(h, buf, 0, (uint)(sz - readStart));
   FileClose(h);
   if(n == 0)
      return true;
   // Reject incomplete final record lacking a trailing newline delimiter.
   if(buf[n - 1] != '\n' && buf[n - 1] != '\r')
      return false;
   string chunk = CharArrayToString(buf, 0, n);
   string lines[];
   int count = StringSplit(chunk, '\n', lines);
   string lastLine = "";
   for(int i = count - 1; i >= 0; i--)
   {
      string cand = lines[i];
      StringTrimLeft(cand);
      StringTrimRight(cand);
      if(StringLen(cand) > 0)
      {
         lastLine = cand;
         break;
      }
   }
   if(StringLen(lastLine) == 0 || StringFind(lastLine, "schema_version") == 0)
      return true;
   string cols[];
   int colCount = StringSplit(lastLine, ',', cols);
   // Require complete 31-column PV_MEMORY_V2 schema during tail recovery.
   if(colCount != 31)
      return false;
   if(cols[0] != "PV_MEMORY_V2" || cols[3] != g_datasetId ||
      cols[10] != _Symbol || cols[11] != EnumToString(_Period))
      return false;
   string tickStr = cols[9];
   StringTrimLeft(tickStr);
   StringTrimRight(tickStr);
   for(int i = 0; i < StringLen(tickStr); i++)
   {
      ushort ch = StringGetCharacter(tickStr, i);
      if(ch < '0' || ch > '9')
         return false;
   }
   long val = StringToInteger(tickStr);
   if(val <= 0)
      return false;
   outTailTickMsc = val;
   return true;
}

string BuildConfigId()
{
   return "OHLC_V4_" +
      EnumToString(_Period) + "_B" +
      IntegerToString(InpProfileBars) + "_N" +
      IntegerToString(InpBins) + "_C" +
      (InpIncludeCurrentBar ? "1" : "0") + "_S" +
      IntegerToString(InpSampleSeconds) + "_D" +
      IntegerToString(InpMaxCaptureDurationMs) + "_" +
      InpTimestampAuthority;
}

string ConfigShortTag(const string cfg)
{
   uint h = 2166136261;
   for(int i = 0; i < StringLen(cfg); i++)
   {
      h ^= (uint)StringGetCharacter(cfg, i);
      h *= 16777619;
   }
   return StringFormat("%08X", h);
}

bool VerifyOrCreateDatasetConfig()
{
   if(FileIsExist(g_configFilename, FILE_COMMON))
   {
      int cf = FileOpen(g_configFilename, FILE_READ | FILE_TXT | FILE_ANSI | FILE_COMMON);
      if(cf == INVALID_HANDLE)
         return false;
      string existing = FileReadString(cf);
      FileClose(cf);
      StringTrimLeft(existing);
      StringTrimRight(existing);
      if(existing != g_configId)
      {
         Print("PV_RECORDER_V2_CONFIG_MISMATCH existing=", existing, " current=", g_configId);
         return false;
      }
      return true;
   }
   int cf = FileOpen(g_configFilename, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(cf == INVALID_HANDLE)
      return false;
   FileWriteString(cf, g_configId + "\n");
   FileFlush(cf);
   FileClose(cf);
   return true;
}

void WriteSessionStats()
{
   if(g_statsFilename == "")
      return;
   int sf = FileOpen(g_statsFilename, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(sf == INVALID_HANDLE)
      return;
   string json =
      "{\n"
      "  \"session_id\": \"" + g_sessionId + "\",\n"
      "  \"dataset_id\": \"" + g_datasetId + "\",\n"
      "  \"accepted_snapshots\": " + IntegerToString(g_rows) + ",\n"
      "  \"rejected_snapshots\": " + IntegerToString(g_rowsRejected) + ",\n"
      "  \"reject_duplicate\": " + IntegerToString(g_rejectDuplicate) + ",\n"
      "  \"reject_freshness\": " + IntegerToString(g_rejectFreshness) + ",\n"
      "  \"reject_history\": " + IntegerToString(g_rejectHistory) + ",\n"
      "  \"reject_slow\": " + IntegerToString(g_rejectSlow) + ",\n"
      "  \"reject_ambiguous\": " + IntegerToString(g_rejectAmbiguous) + ",\n"
      "  \"last_committed_tick_msc\": " + (string)g_lastCommittedTickMsc + "\n"
      "}\n";
   FileWriteString(sf, json);
   FileFlush(sf);
   FileClose(sf);
}

bool PersistWatermark(long tickMsc)
{
   int wm = FileOpen(g_watermarkFilename, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(wm == INVALID_HANDLE)
      return false;
   FileWriteString(wm, (string)tickMsc + "\n");
   FileFlush(wm);
   FileClose(wm);
   return true;
}

bool WriteSessionManifest()
{
   int mf = FileOpen(g_manifestFilename, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(mf == INVALID_HANDLE)
   {
      Print("PV_RECORDER_V2_MANIFEST_ERROR=", GetLastError());
      return false;
   }
   string json =
      "{\n"
      "  \"schema_version\": \"PV_RECORDER_MANIFEST_V2\",\n"
      "  \"recorder_version\": \"PV_RECORDER_V2\",\n"
      "  \"data_schema_version\": \"PV_MEMORY_V2\",\n"
      "  \"session_id\": \"" + g_sessionId + "\",\n"
      "  \"dataset_id\": \"" + g_datasetId + "\",\n"
      "  \"config_id\": \"" + g_configId + "\",\n"
      "  \"formula_version\": \"OHLC_TICK_RANGE_V4_EST\",\n"
      "  \"startup_utc\": \"" + FormatUtcIso(TimeGMT()) + "\",\n"
      "  \"symbol\": \"" + _Symbol + "\",\n"
      "  \"timeframe\": \"" + EnumToString(_Period) + "\",\n"
      "  \"profile_bars\": " + IntegerToString(InpProfileBars) + ",\n"
      "  \"bin_count\": " + IntegerToString(InpBins) + ",\n"
      "  \"include_current_bar\": " + (InpIncludeCurrentBar ? "true" : "false") + ",\n"
      "  \"sample_seconds\": " + IntegerToString(InpSampleSeconds) + ",\n"
      "  \"timestamp_authority\": \"" + InpTimestampAuthority + "\",\n"
      "  \"max_capture_duration_ms\": " + IntegerToString(InpMaxCaptureDurationMs) + ",\n"
      "  \"source_sha256\": \"" + InpSourceSha256 + "\",\n"
      "  \"ex5_sha256\": \"VERIFY_OFFLINE\",\n"
      "  \"trading_enabled\": false\n"
      "}\n";
   FileWriteString(mf, json);
   FileFlush(mf);
   FileClose(mf);
   return true;
}

bool OpenRecorder()
{
   string symbol = SafeSymbolName(_Symbol);
   string ns = SafeSymbolName(InpDatasetNamespace);
   if(StringLen(ns) == 0)
      ns = "V2_DIAG";
   g_configId = BuildConfigId();
   string cfgTag = ConfigShortTag(g_configId);
   string stem = ns + "_" + symbol + "_" + EnumToString(_Period) + "_" + cfgTag + "_observations_v2";
   g_datasetId = "PV_" + ns + "_" + symbol + "_" + EnumToString(_Period) + "_" + cfgTag;
   g_filename = g_baseDir + "\\" + stem + ".csv";
   g_lockFilename = g_baseDir + "\\" + stem + ".lock";
   g_watermarkFilename = g_baseDir + "\\" + stem + ".watermark";
   g_configFilename = g_baseDir + "\\" + stem + ".config";
   g_manifestFilename = g_baseDir + "\\sessions\\" + g_sessionId + "\\manifest.json";
   g_statsFilename = g_baseDir + "\\sessions\\" + g_sessionId + "\\stats.json";

   if(!AcquireDatasetLock())
      return false;

   if(!VerifyOrCreateDatasetConfig())
   {
      ReleaseDatasetLock();
      return false;
   }

   long wmTick = -1;
   long tailTick = -1;
   if(!RecoverWatermark(wmTick) || !ReadCsvTailTickMsc(tailTick))
   {
      Print("PV_RECORDER_V2_CORRUPT_WATERMARK_OR_CSV_TAIL");
      ReleaseDatasetLock();
      return false;
   }
   if(wmTick > 0 && tailTick <= 0)
   {
      Print("PV_RECORDER_V2_WATERMARK_WITHOUT_CSV_DATA wm=", wmTick);
      ReleaseDatasetLock();
      return false;
   }
   if(wmTick > 0 && tailTick > 0 && wmTick > tailTick)
   {
      Print("PV_RECORDER_V2_WATERMARK_AHEAD_OF_CSV_TAIL wm=", wmTick, " tail=", tailTick);
      ReleaseDatasetLock();
      return false;
   }
   g_lastCommittedTickMsc = MathMax(wmTick, tailTick);
   if(tailTick > wmTick && tailTick > 0)
      PersistWatermark(tailTick);

   g_file = FileOpen(
      g_filename,
      FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ,
      ','
   );
   if(g_file == INVALID_HANDLE)
   {
      Print("PV_RECORDER_V2_FILE_ERROR=", GetLastError());
      ReleaseDatasetLock();
      return false;
   }

   bool empty = (FileSize(g_file) == 0);
   FileSeek(g_file, 0, SEEK_END);

   if(empty)
   {
      uint hdr = FileWrite(
         g_file,
         "schema_version",
         "formula_version",
         "session_id",
         "dataset_id",
         "tick_event_msc",
         "capture_start_utc_msc",
         "profile_complete_utc_msc",
         "calc_duration_us",
         "feature_available_utc_msc",
         "tick_server_msc",
         "symbol",
         "timeframe",
         "bar_time",
         "source_bar_count",
         "bid",
         "ask",
         "spread_price",
         "buy_pct_est",
         "sell_pct_est",
         "delta_pp_est",
         "poc_price",
         "vah_price",
         "val_price",
         "profile_min",
         "profile_step",
         "bin_count",
         "peak_activity",
         "total_activity",
         "buy_bins",
         "sell_bins",
         "volume_bins"
      );
      if(hdr == 0)
      {
         FileClose(g_file);
         g_file = INVALID_HANDLE;
         ReleaseDatasetLock();
         return false;
      }
      FileFlush(g_file);
   }

   return WriteSessionManifest();
}

bool CalculateProfile(
   double &buyPct,
   double &sellPct,
   double &delta,
   double &pocPrice,
   double &vahPrice,
   double &valPrice,
   double &profileMin,
   double &profileStep,
   double &peak,
   double &total,
   int &copiedBars
)
{
   MqlRates rates[];
   int fromBar = InpIncludeCurrentBar ? 0 : 1;
   copiedBars = CopyRates(_Symbol, _Period, fromBar, InpProfileBars, rates);

   // Require exact configured history count; reject partial history.
   if(copiedBars != InpProfileBars)
      return false;

   double lowest = DBL_MAX;
   double highest = -DBL_MAX;

   for(int i = 0; i < copiedBars; i++)
   {
      if(!ValidateRateGeometry(rates[i]))
         return false;
      lowest = MathMin(lowest, rates[i].low);
      highest = MathMax(highest, rates[i].high);
   }

   if(highest <= lowest)
      return false;

   profileMin = lowest;
   profileStep = (highest - lowest) / InpBins;
   if(profileStep <= 0.0 || !MathIsValidNumber(profileStep))
      return false;

   ResetBins();

   for(int i = 0; i < copiedBars; i++)
   {
      double lo = rates[i].low;
      double hi = rates[i].high;
      double cl = rates[i].close;
      double activity = (double)rates[i].tick_volume;
      if(activity <= 0.0)
         continue;

      double range = hi - lo;
      double closePosition = 0.5;
      if(range > 0.0)
         closePosition = MathMax(0.0, MathMin(1.0, (cl - lo) / range));

      double fractionBuy = 0.15 + 0.70 * closePosition;
      if(range < _Point)
      {
         int index = (int)((cl - profileMin) / profileStep);
         index = MathMax(0, MathMin(InpBins - 1, index));
         g_vol[index] += activity;
         g_buy[index] += activity * fractionBuy;
         g_sell[index] += activity * (1.0 - fractionBuy);
         continue;
      }

      for(int b = 0; b < InpBins; b++)
      {
         double lower = profileMin + b * profileStep;
         double upper = lower + profileStep;
         double overlap = MathMax(0.0, MathMin(upper, hi) - MathMax(lower, lo));
         if(overlap <= 0.0)
            continue;
         double part = activity * overlap / range;
         g_vol[b] += part;
         g_buy[b] += part * fractionBuy;
         g_sell[b] += part * (1.0 - fractionBuy);
      }
   }

   total = 0.0;
   peak = 0.0;
   double totalBuy = 0.0;
   double totalSell = 0.0;
   int pocIndex = -1;

   for(int b = 0; b < InpBins; b++)
   {
      total += g_vol[b];
      totalBuy += g_buy[b];
      totalSell += g_sell[b];
      if(g_vol[b] > peak)
      {
         peak = g_vol[b];
         pocIndex = b;
      }
   }

   if(total <= 0.0 || pocIndex < 0)
      return false;

   buyPct = 100.0 * totalBuy / total;
   sellPct = 100.0 * totalSell / total;
   delta = buyPct - sellPct;
   pocPrice = profileMin + (pocIndex + 0.5) * profileStep;

   int left = pocIndex;
   int right = pocIndex;
   double captured = g_vol[pocIndex];
   double target = 0.70 * total;

   while(captured < target && (left > 0 || right < InpBins - 1))
   {
      double below = left > 0 ? g_vol[left - 1] : -1.0;
      double above = right < InpBins - 1 ? g_vol[right + 1] : -1.0;
      if(above >= below && right < InpBins - 1)
      {
         right++;
         captured += g_vol[right];
      }
      else if(left > 0)
      {
         left--;
         captured += g_vol[left];
      }
      else
         break;
   }

   vahPrice = profileMin + (right + 1) * profileStep;
   valPrice = profileMin + left * profileStep;
   return true;
}

void CaptureSnapshot()
{
   if(g_file == INVALID_HANDLE)
      return;

   MqlTick tickBefore;
   if(!SymbolInfoTick(_Symbol, tickBefore))
      return;
   if(!ValidateGeometry(tickBefore))
   {
      g_rowsRejected++;
      g_rejectFreshness++;
      return;
   }

   long nowUtcSec = (long)TimeGMT();
   if(!ValidateTickFreshness(tickBefore, nowUtcSec))
   {
      g_rowsRejected++;
      g_rejectFreshness++;
      return;
   }

   if(tickBefore.time_msc <= g_lastCommittedTickMsc)
   {
      g_rowsRejected++;
      g_rejectDuplicate++;
      return;
   }

   datetime barTimeBefore = iTime(_Symbol, _Period, 0);
   if(barTimeBefore <= 0)
   {
      g_rowsRejected++;
      g_rejectHistory++;
      return;
   }

   long captureStartUtcSec = (long)TimeGMT();
   // Conservative upper bound accounting for 1s resolution of TimeGMT():
   // true UTC at start is in [captureStartUtcSec*1000, captureStartUtcSec*1000 + 999].
   long captureStartUtcMsc = captureStartUtcSec * 1000;
   ulong startUs = GetMicrosecondCount();

   double buyPct = 0.0, sellPct = 0.0, delta = 0.0;
   double poc = 0.0, vah = 0.0, val = 0.0;
   double low = 0.0, step = 0.0, peak = 0.0, total = 0.0;
   int copiedBars = 0;

   if(!CalculateProfile(
      buyPct, sellPct, delta, poc, vah, val,
      low, step, peak, total, copiedBars
   ))
   {
      g_rowsRejected++;
      g_rejectHistory++;
      return;
   }

   ulong calcUs = GetMicrosecondCount() - startUs;
   long profileCompleteUtcSec = (long)TimeGMT();
   if(profileCompleteUtcSec < captureStartUtcSec)
   {
      g_rowsRejected++;
      g_rejectAmbiguous++;
      Print("PV_RECORDER_V2_REJECT_CLOCK_JUMP");
      return;
   }
   long calcMsCeil = (long)((calcUs + 999) / 1000);
   long profileCompleteUtcMsc = MathMax(
      profileCompleteUtcSec * 1000 + 999,
      captureStartUtcMsc + 999 + calcMsCeil
   );

   if(calcMsCeil > InpMaxCaptureDurationMs)
   {
      g_rowsRejected++;
      g_rejectSlow++;
      Print("PV_RECORDER_V2_REJECT_SLOW_CAPTURE_US=", calcUs);
      return;
   }

   // Re-read tick and active bar after profile calculation to reject mid-capture races.
   MqlTick tickAfter;
   if(!SymbolInfoTick(_Symbol, tickAfter))
   {
      g_rowsRejected++;
      g_rejectAmbiguous++;
      return;
   }
   datetime barTimeAfter = iTime(_Symbol, _Period, 0);
   if(tickAfter.time_msc != tickBefore.time_msc || barTimeAfter != barTimeBefore)
   {
      g_rowsRejected++;
      g_rejectAmbiguous++;
      Print("PV_RECORDER_V2_REJECT_AMBIGUOUS_SNAPSHOT");
      return;
   }

   long featureAvailableUtcMsc = profileCompleteUtcMsc;

   uint written = FileWrite(
      g_file,
      "PV_MEMORY_V2",
      "OHLC_TICK_RANGE_V4_EST",
      g_sessionId,
      g_datasetId,
      (string)tickBefore.time_msc,
      (string)captureStartUtcMsc,
      (string)profileCompleteUtcMsc,
      (string)calcUs,
      (string)featureAvailableUtcMsc,
      (string)tickBefore.time_msc,
      _Symbol,
      EnumToString(_Period),
      (string)barTimeBefore,
      copiedBars,
      DoubleToString(tickBefore.bid, _Digits),
      DoubleToString(tickBefore.ask, _Digits),
      DoubleToString(tickBefore.ask - tickBefore.bid, _Digits),
      DoubleToString(buyPct, 5),
      DoubleToString(sellPct, 5),
      DoubleToString(delta, 5),
      DoubleToString(poc, _Digits),
      DoubleToString(vah, _Digits),
      DoubleToString(val, _Digits),
      DoubleToString(low, _Digits),
      DoubleToString(step, 8),
      InpBins,
      DoubleToString(peak, 5),
      DoubleToString(total, 5),
      PackVector(g_buy, InpBins),
      PackVector(g_sell, InpBins),
      PackVector(g_vol, InpBins)
   );

   if(written == 0)
   {
      Print("PV_RECORDER_V2_WRITE_ERROR=", GetLastError());
      return;
   }

   FileFlush(g_file);
   if(!PersistWatermark(tickBefore.time_msc))
      Print("PV_RECORDER_V2_WATERMARK_WARN=", GetLastError());

   g_lastCommittedTickMsc = tickBefore.time_msc;
   g_rows++;
   if(g_rows == 1 || g_rows % 10 == 0)
      WriteSessionStats();
}

int OnInit()
{
   if(InpProfileBars < 30 || InpProfileBars > 1000 ||
      InpBins < 16 || InpBins > MAX_BINS ||
      InpSampleSeconds < 1 || InpSampleSeconds > 60 ||
      InpMaxCaptureDurationMs < 1 || InpMaxCaptureDurationMs > 5000 ||
      InpTimestampAuthority != "UNIX_UTC")
      return INIT_PARAMETERS_INCORRECT;

   g_sessionId = GenerateSessionId();
   if(!OpenRecorder())
      return INIT_FAILED;

   if(!EventSetTimer(InpSampleSeconds))
   {
      Print("PV_RECORDER_V2_TIMER_ERROR=", GetLastError());
      FileClose(g_file);
      g_file = INVALID_HANDLE;
      ReleaseDatasetLock();
      return INIT_FAILED;
   }

   CaptureSnapshot();
   WriteSessionStats();
   return INIT_SUCCEEDED;
}

void OnTimer()
{
   CaptureSnapshot();
}

void OnTick()
{
}

void OnDeinit(const int reason)
{
   EventKillTimer();
   WriteSessionStats();
   if(g_file != INVALID_HANDLE)
   {
      FileFlush(g_file);
      FileClose(g_file);
      g_file = INVALID_HANDLE;
   }
   ReleaseDatasetLock();
   Print("PV_RECORDER_V2_STOPPED accepted=", g_rows, " rejected=", g_rowsRejected, " reason=", reason);
}
