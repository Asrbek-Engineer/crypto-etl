use CryptoETL;

create table dbo.klines (
	symbol varchar(20) not null,
	open_time datetime2 not null,
	open_price decimal(18, 8),
	high_price decimal(18, 8),
	low_price decimal(18, 8),
	close_price decimal(18, 8),
	volume decimal(28, 8),
	loaded_at datetime2 default sysutcdatetime(),
	constraint pk_klines primary key(symbol, open_time)
)