
#property strict
#property version "1.00"
#property description "PulseViper Volume Memory"
#property description "Research-only. Never places trades."

// PulseViper Live Volume Memory V1
// Standalone native MT5 recorder.
// No orders, no Python, no external API.
//
// Formula is based on the previously discussed
// Volume Profile V4 prototype.
// Must be compared against the working indicator
// before using as exact-match training features.

input int InpProfileBars = 120;
input int InpBins = 64;
input int InpSampleSeconds = 1;
input int InpFlushEvery = 10;
input bool InpIncludeCurrentBar = true;

#define MAX_BINS 128

double g_buy[MAX_BINS];
double g_sell[MAX_BINS];
double g_vol[MAX_BINS];

int g_file = INVALID_HANDLE;
string g_filename = "";
long g_lastTickMsc = -1;
int g_rows = 0;


// Format one vector as pipe-separated values.
// Price grid metadata is recorded separately,
// so each bin's price can be reconstructed.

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


bool OpenRecorder()
{
   string symbol = SafeSymbolName(_Symbol);

   g_filename =
      "PulseViper\\VolumeMemory\\" +
      symbol + "_" +
      EnumToString(_Period) +
      "_observations.csv";

   g_file = FileOpen(
      g_filename,
      FILE_READ |
      FILE_WRITE |
      FILE_CSV |
      FILE_ANSI |
      FILE_COMMON |
      FILE_SHARE_READ,
      ','
   );

   if(g_file == INVALID_HANDLE)
   {
      Print(
         "PV_RECORDER_FILE_ERROR=",
         GetLastError()
      );
      return false;
   }

   bool empty = (FileSize(g_file) == 0);

   FileSeek(g_file, 0, SEEK_END);

   if(empty)
   {
      FileWrite(
         g_file,
         "schema_version",
         "formula_version",
         "sample_local",
         "tick_server_msc",
         "symbol",
         "timeframe",
         "bar_time",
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

      FileFlush(g_file);
   }

   return true;
}


// Build the same style of candle-distributed
// tick-volume profile as the V4 prototype.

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
   double &total
)
{
   MqlRates rates[];

   int fromBar = InpIncludeCurrentBar ? 0 : 1;

   int copied = CopyRates(
      _Symbol,
      _Period,
      fromBar,
      InpProfileBars,
      rates
   );

   if(copied < 30)
      return false;

   double lowest = DBL_MAX;
   double highest = -DBL_MAX;

   for(int i = 0; i < copied; i++)
   {
      lowest = MathMin(
         lowest, rates[i].low
      );

      highest = MathMax(
         highest, rates[i].high
      );
   }

   if(highest <= lowest)
      return false;

   profileMin = lowest;
   profileStep = (highest - lowest) / InpBins;

   if(profileStep <= 0.0)
      return false;

   ResetBins();

   for(int i = 0; i < copied; i++)
   {
      double lo = rates[i].low;
      double hi = rates[i].high;
      double cl = rates[i].close;

      double activity =
         (double)rates[i].tick_volume;

      if(activity <= 0.0)
         continue;

      double range = hi - lo;

      double closePosition = 0.5;

      if(range > 0.0)
      {
         closePosition = (cl - lo) / range;

         closePosition = MathMax(
            0.0,
            MathMin(1.0, closePosition)
         );
      }

      // Estimated directional weighting.
      // NOT true aggressor trade volume.
      double fractionBuy =
         0.15 + 0.70 * closePosition;

      if(range < _Point)
      {
         int index = (int)(
            (cl - profileMin) / profileStep
         );

         index = MathMax(
            0, MathMin(InpBins - 1, index)
         );

         g_vol[index] += activity;

         g_buy[index] +=
            activity * fractionBuy;

         g_sell[index] +=
            activity * (1.0 - fractionBuy);

         continue;
      }

      for(int b = 0; b < InpBins; b++)
      {
         double lower =
            profileMin + b * profileStep;

         double upper = lower + profileStep;

         double overlap = MathMax(
            0.0,
            MathMin(upper, hi) -
            MathMax(lower, lo)
         );

         if(overlap <= 0.0)
            continue;

         double part =
            activity * overlap / range;

         g_vol[b] += part;

         g_buy[b] += part * fractionBuy;

         g_sell[b] +=
            part * (1.0 - fractionBuy);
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

   pocPrice =
      profileMin +
      (pocIndex + 0.5) * profileStep;

   // Expand the value area from POC,
   // targeting 70% of profile activity.
   int left = pocIndex;
   int right = pocIndex;

   double captured = g_vol[pocIndex];
   double target = 0.70 * total;

   while(captured < target &&
         (left > 0 || right < InpBins - 1))
   {
      double below = left > 0
         ? g_vol[left - 1] : -1.0;

      double above = right < InpBins - 1
         ? g_vol[right + 1] : -1.0;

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
      {
         break;
      }
   }

   vahPrice =
      profileMin + (right + 1) * profileStep;

   valPrice =
      profileMin + left * profileStep;

   return true;
}


void CaptureSnapshot()
{
   if(g_file == INVALID_HANDLE)
      return;

   MqlTick tick;

   if(!SymbolInfoTick(_Symbol, tick))
      return;

   if(tick.bid <= 0.0 ||
      tick.ask <= 0.0 ||
      tick.time_msc <= 0)
      return;

   // Avoid repeatedly recording exactly
   // the same market quote.
   if(tick.time_msc == g_lastTickMsc)
      return;

   double buyPct = 0.0;
   double sellPct = 0.0;
   double delta = 0.0;
   double poc = 0.0;
   double vah = 0.0;
   double val = 0.0;
   double low = 0.0;
   double step = 0.0;
   double peak = 0.0;
   double total = 0.0;

   if(!CalculateProfile(
      buyPct, sellPct, delta,
      poc, vah, val, low, step,
      peak, total
   ))
      return;

   datetime barTime = iTime(
      _Symbol, _Period, 0
   );

   string localTime = TimeToString(
      TimeLocal(),
      TIME_DATE | TIME_SECONDS
   );

   uint written = FileWrite(
      g_file,
      "PV_MEMORY_V1",
      "OHLC_TICK_RANGE_V4_EST",
      localTime,
      (string)tick.time_msc,
      _Symbol,
      EnumToString(_Period),
      (string)barTime,
      DoubleToString(tick.bid, _Digits),
      DoubleToString(tick.ask, _Digits),
      DoubleToString(
         tick.ask - tick.bid, _Digits
      ),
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
      Print(
         "PV_RECORDER_WRITE_ERROR=",
         GetLastError()
      );
      return;
   }

   g_lastTickMsc = tick.time_msc;
   g_rows++;

   if(g_rows % InpFlushEvery == 0)
      FileFlush(g_file);

   if(g_rows == 1 || g_rows % 60 == 0)
   {
      Print(
         "PV_RECORDER_OK rows=", g_rows,
         " BUY=", DoubleToString(buyPct,2),
         "% SELL=", DoubleToString(sellPct,2),
         "% POC=", DoubleToString(poc,_Digits)
      );
   }
}


int OnInit()
{
   if(InpProfileBars < 30 ||
      InpProfileBars > 1000 ||
      InpBins < 16 ||
      InpBins > MAX_BINS ||
      InpSampleSeconds < 1 ||
      InpSampleSeconds > 60 ||
      InpFlushEvery < 1 ||
      InpFlushEvery > 100)
   {
      return INIT_PARAMETERS_INCORRECT;
   }

   if(!OpenRecorder())
      return INIT_FAILED;

   if(!EventSetTimer(InpSampleSeconds))
   {
      Print(
         "PV_RECORDER_TIMER_ERROR=",
         GetLastError()
      );

      FileClose(g_file);
      g_file = INVALID_HANDLE;
      return INIT_FAILED;
   }

   Print(
      "PV_RECORDER_STARTED symbol=", _Symbol,
      " period=", EnumToString(_Period),
      " file=", g_filename
   );

   CaptureSnapshot();

   return INIT_SUCCEEDED;
}


void OnTimer()
{
   CaptureSnapshot();
}


void OnTick()
{
   // Intentionally empty.
   // A timer gives a bounded CPU workload.
}


void OnDeinit(const int reason)
{
   EventKillTimer();

   if(g_file != INVALID_HANDLE)
   {
      FileFlush(g_file);
      FileClose(g_file);
      g_file = INVALID_HANDLE;
   }

   Print(
      "PV_RECORDER_STOPPED rows=", g_rows,
      " reason=", reason
   );
}
