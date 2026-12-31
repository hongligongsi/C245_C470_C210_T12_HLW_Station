/**
 * @file board.h
 * @brief 板级引脚与硬件参数定义
 *        依据控制板原理图 JBC245_1070 V1.2 (2.8寸屏), 并与开源工程
 *        「T12_JBC470-245-210通用焊台」V1.4~V1.7 各版逐脚核对一致:
 *        V1.2/V1.4/V1.5/V1.6/V1.7 的 MCU 引脚分配完全相同
 *        (仅地网络命名 AGND/GND、以及模拟/功率器件选型随版本变化)
 *
 * 主控: HC32F460JETA-LQFP48
*/
#pragma once
#include <Arduino.h>

// ---------------------------------------------------------------------------
// 固件标识 (「关于本机」页显示)
// ---------------------------------------------------------------------------
#define FW_VERSION "1.3.2"
#define FW_BUILD_TIME __DATE__ " " __TIME__
#define MCU_NAME "HC32F460JETA"

// ---------------------------------------------------------------------------
// 引脚定义 (与原理图网络标号一一对应)
// ---------------------------------------------------------------------------
// EC11 旋转编码器 (33k/10k 上拉 + RC 滤波, 低电平有效)
#define PIN_ENC_B PA0 // EC11-B
#define PIN_ENC_A PA1 // EC11-A
#define PIN_ENC_C PA2 // EC11-C  按键

// HLW 手柄座 / 换芯 (U10, 33k 上拉, 低电平有效)
#define PIN_HLW_SW PA3  // HLW_SW  换芯/支架
#define PIN_HLW_SLE PA4 // HLW_SLE 休眠

// 模拟输入
#define PIN_GET_ID PA5      // GET_ID      手柄ID识别
#define PIN_ADC_CURRENT PA6 // ADC_CURRENT 加热电流
#define PIN_T12_AD PA7      // T12-AD      烙铁头温度(运放输出)
#define PIN_PWR_ADC PB0     // PWR_ADC     24-48V 输入电压

// T12 支架休眠信号 (低电平有效; 板上 R16 330k 上拉到 3.3V)
// 物理脚 30 = PA9 (V1.2/V1.7 及更早版本均如此)
#define PIN_SLEEP PA9

// 加热 PWM (TIMA1 硬件PWM, 高电平=加热, R32->Q3->Q4 P-MOS 驱动 T12-IN)
// 物理脚 31 = PA10 (TIMA1_CH3; V1.2/V1.7 及更早版本均如此)
#define PIN_HEATER_PWM PA10

// SPI 屏 (软件 SPI), 引脚按 JBC245_1070 V1.2 原理图:
//   CS=PA15  CLK=PB3  SDA=PB5  A0(DC)=PB6  RST=PB7  LED=PB9
#define PIN_TFT_CS PA15
#define PIN_TFT_CLK PB3
#define PIN_TFT_SDA PB5
#define PIN_TFT_DC PB6 // TFT_A0
#define PIN_TFT_RST PB7
#define PIN_TFT_LED PB9 // 背光, 高电平点亮 (物理脚 46, 经三极管驱动 TFT_LEDK)

// 蜂鸣器 (物理脚 45 = PB8, 经三极管驱动 2.7kHz 无源蜂鸣器)
#define PIN_BEEP PB8

// ---------------------------------------------------------------------------
// 模拟通道硬件参数
// ---------------------------------------------------------------------------
// ADC: 12bit, VREF 3.3V
#define ADC_VREF_MV 3300.0f
#define ADC_FULL 4095.0f

// 热电偶运放 U1.2 (GS8552): 差分增益 G = R9/R10 = 1M/4.7k
// 可在 platformio.ini 用 -DTC_AMP_GAIN=xxx 覆盖以校准温度
#ifndef TC_AMP_GAIN
#define TC_AMP_GAIN (1000000.0f / 4700.0f) // 212.77
#endif
// K 型热电偶灵敏度 (约 41 uV/°C, 0-400°C 平均)
#define TC_SEEBEK_UV_PER_C 41.0f
// T12-AD 断线判定: R14(100k) 上拉, 烙铁头未接时运放输出接近满幅
#define TIP_RAW_OPEN 3750    // > 3.03V 认为无烙铁头
#define TIP_RAW_PRESENT 3550 // 回差
// 冷结补偿: 芯片内部温度相对手柄接口温度的偏移 (°C), 可在菜单校准
#ifndef CJC_OFFSET_C
#define CJC_OFFSET_C (-3.0f)
#endif

// 输入电压分压: R1=47k 上, R3=5k 电位器(下, 实物需标定)
// Vbus = Vadc * (Rtop+Rbot)/Rbot, 以下为默认值, 用实测电压在菜单中校准
#ifndef VDIV_RTOP_K
#define VDIV_RTOP_K 47.0f
#endif
#ifndef VDIV_RBOT_K
#define VDIV_RBOT_K 3.30f
#endif
#define VBUS_DIV_K ((VDIV_RTOP_K + VDIV_RBOT_K) / VDIV_RBOT_K)

// 电流采样: R30=5mΩ, U1.1 增益 G = R24/R34 = 200k/10k = 20
// V = I * 0.005 * 20 = I*0.1  =>  I(A) = Vadc / 0.1
#define CURRSENSE_GAIN 20.0f
#define CURRSENSE_R_MOHM 5.0f
#define CURRENT_V_PER_A (CURRSENSE_R_MOHM / 1000.0f * CURRSENSE_GAIN) // 0.1 V/A

// 保护阈值
#define VBUS_UV_FAULT 17.0f  // 欠压 V
#define VBUS_OV_FAULT 50.5f  // 过压 V (48V 电源上限留余量)
#define TEMP_FAULT_C 480.0f  // 超温保护(锁定, 需手动清除)
#define TEMP_HARD_OFF_C                                                        \
  470.0f // 绝对超温强关: 对应原厂 0x21FDE, >470°C 跳过 PID 直接输出 0
#define TEMP_ABS_MAX_C 450   // 设定值/校准允许的绝对上限(菜单与 Flash 校验)
#define CURRENT_FAULT_A 6.0f // 过流保护

// 供电电压-手柄匹配窗口 (高压版 24V/48V 双压):
//   T12/C210/C245 额定 24V; C470 额定 48V; 超出窗口报 V/TIP 故障
//   (24V 窗口上限 34V 同时防止 48V 误插烧毁 24V 发热芯)
#ifndef VTIP_LO_24
#define VTIP_LO_24 18.0f
#endif
#ifndef VTIP_HI_24
#define VTIP_HI_24 34.0f
#endif
#ifndef VTIP_LO_48
#define VTIP_LO_48 40.0f
#endif
#ifndef VTIP_HI_48
#define VTIP_HI_48 52.0f
#endif

// PID 输出的"功率%"以该标称电压下的满功率为基准:
// 实际占空比按 (NOMINAL_VBUS/Vbus)^2 前馈补偿(P=U^2/R),
// 使 19V/24V/32V 等不同电源下的控温增益与实际功率保持一致。
// 24V 时补偿系数=1(与旧行为完全相同), 可用 -DNOMINAL_VBUS=xx 覆盖。
#ifndef NOMINAL_VBUS
#define NOMINAL_VBUS 24.0f
#endif
// 前馈系数上限: 异常低压时限制占空比放大倍数(欠压故障本身会停热)
#ifndef VFF_GAIN_MAX
#define VFF_GAIN_MAX 4.0f
#endif

// 温度通道合理性检测: 加热占空比持续 >SENSOR_NO_RISE_DUTY 达 SENSOR_NO_RISE_MS
// 而温度上升不足 SENSOR_NO_RISE_C -> 判温度信号异常(传感器短路/运放故障/MOS
// 不加热)
#define SENSOR_NO_RISE_DUTY 128          // >50% 占空比
#define SENSOR_NO_RISE_MS (8UL * 1000UL) // 持续 8s
#define SENSOR_NO_RISE_C 5.0f            // 温升不足 5C

// C210 发热芯极细, 满功率长时间加热易烧毁/过热:
// 识别为 C210 时输出强制钳位到该百分比(参考 KSGER 类固件, C210 限 60%)。
// C245/T12 不钳位, 仍受用户 POWER 菜单的全局功率上限约束。
#ifndef C210_POWER_LIMIT_PCT
#define C210_POWER_LIMIT_PCT 60.0f
#endif

// ---------------------------------------------------------------------------
// 控制参数
// ---------------------------------------------------------------------------
#define PWM_MAX 255
#define TEMP_MIN_C 100
#define TEMP_MAX_C 450
#define TEMP_DEFAULT_C 350

// ---------------------------------------------------------------------------
// 出厂默认参数(只影响"Flash 无有效配置"的首次开机 / 系统重置后的值):
//   批量出货时可一机一参, 例如 platformio.ini 里加
//     -DCFG_BOOT_TEMP=320 -DCFG_SLEEP_MIN=3
//   即用版也可以在「无键设置」里改开机温度与休眠时间, 不必重新编译。
// ---------------------------------------------------------------------------
#ifndef CFG_BOOT_TEMP
#define CFG_BOOT_TEMP TEMP_DEFAULT_C // 开机温度(= 快捷温度第二档)
#endif
#ifndef CFG_SLEEP_MIN
#ifdef NO_INPUT
#define CFG_SLEEP_MIN 5 // 即用版: 5 分钟无操作停热
#else
#define CFG_SLEEP_MIN 10
#endif
#endif

// 原厂 PWM 映射(CMPAR = pid×90 + 100, 周期 450)在 pid=0 时约占空比 22%,
// 即加热一旦开启就不低于最低功率。本工程输出为 0~100%:
//   0 表示真关断(到达设定/软刹车/故障), >0 时线性映射到 22%~100%
#ifndef PWM_MIN_ON_PCT
#define PWM_MIN_ON_PCT 22.0f
#endif
// 原厂 PID 反向关断: 误差 < -20°C(超出设定 20°C)时输出直接置 0 并清积分
#ifndef PID_REVERSE_CUTOFF_C
#define PID_REVERSE_CUTOFF_C 20.0f
#endif
#define TEMP_BOOST_ADD_C 48 // 一键升温增量

#define HOLD_SLEEP_MS 2000 // 支架信号持续 -> 休眠
#define SW_TIPOFF_MS 300   // 换芯开关持续 -> 停热
#define BOOST_MAX_MS (60UL * 1000UL)
// 以下时间改为运行时可配(settings), 宏仅作编译期兜底默认
#define TEMP_SLEEP_C 150   // 支架休眠温度(休眠时停热, 此值仅参考)
#define TEMP_STANDBY_C 100 // 待机温度默认
#define STANDBY_MS                                                             \
  (5UL * 60UL * 1000UL) // [弃用] 旧默认, 运行时用 Cfg.standbyTimeMin
#define POWEROFF_MS                                                            \
  (15UL * 60UL * 1000UL) // [弃用] 旧默认, 运行时用 Cfg.sleepTimeMin

#define BEEP_FREQ_HZ 2700

// ---------------------------------------------------------------------------
// 片内 Flash 模拟 EEPROM (存设置)
// HC32F460JETA=512KB(xE), 末 2KB 扇区 0x0007F800 远离代码区(固件<64KB)
// ---------------------------------------------------------------------------
#define SETTINGS_FLASH_ADDR 0x0007F800u
#define FLASH_SECTOR_SIZE 2048u

// 震动/滚珠开关引脚: 本 V1.7 板未引出, 不定义则相关逻辑跳过
// 若有该硬件, 在 platformio.ini 加 -DPIN_VIBRATION=PAx
#ifndef PIN_VIBRATION
// #define PIN_VIBRATION PAx
#endif

// 故障报警输出(对应原厂 0x19EC：过温时把 PA.10 拉高驱动报警指示):
// 本 V1.7 板未引出该网络, 需要时在 platformio.ini 加 -DPIN_ALARM=PAx,
// 故障/过温期间输出高电平(可直接驱动 LED 或外部继电器)。
// #define PIN_ALARM PA10

// ---------------------------------------------------------------------------
// GET_ID(PA5) 手柄型号识别 (GX16-5 端子3=ID, 板内上拉至 3.3V, ADC 12bit):
//   C210: ID(蓝线) 直接接地        -> raw ≈ 0
//   T12 : ID(绿线) 经 10K 电阻接地 -> raw 居中(上拉 10K 时≈2048, 上拉越大越低)
//   C245: ID(蓝线) 悬空            -> raw ≈ 满量程
// 两档边界(实测后可在 platformio.ini 用 -D 覆盖):
//   raw <  TIPID_TH_C210   -> C210
//   raw <  TIPID_TH_C245   -> T12
//   raw >= TIPID_TH_C245   -> C245
// ---------------------------------------------------------------------------
#ifndef TIPID_TH_C210
#define TIPID_TH_C210 400
#endif
#ifndef TIPID_TH_C245
#define TIPID_TH_C245 3000
#endif
