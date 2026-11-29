merge dbo.klines as t
using dbo.stg_klines as s
    on  t.symbol = s.symbol
    and t.open_time = s.open_time
when matched then
    update set
		open_price = s.open_price,
		high_price = s.high_price,
		low_price = s.low_price,
		close_price = s.close_price,
		volume = s.volume,
		loaded_at = sysutcdatetime()
when not matched by target then
    insert (symbol, open_time, open_price, high_price, low_price, close_price, volume) 
	values (s.symbol, s.open_time, s.open_price, s.high_price, s.low_price, s.close_price, s.volume);