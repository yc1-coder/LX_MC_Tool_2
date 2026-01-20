'''
        2025.11.25.10:09
        核心目标:
		将Eff/BT.csv和S1P/BT.s1p和补偿公式数据.csv数据放到一个csv的不同的工作簿
	    框架模块:
		1. 配置模块：定义两个文件夹路径、共同列名、文件名字、输出路径；
		2. 读取Eff/CSV模块：遍历CSV文件夹→读每个CSV→设计前三列→拼接所有CSV→计算每个test case的均值和每个config的标准差；
		3. 处理S1P/.s1p模块：遍历.s1p文件夹→读每个.s1p→转换成CSV→设计前三列→拼接所有的CSV→计算每个test case的均值;
		4. 将2和3的数据带入公式→得到和2相同的格式数据→存到第三个工作簿
		5. 带入数据画图
'''
import csv
from pathlib import Path
import pandas as pd
import numpy as np
from io import StringIO
import skrf as rf

# ---------------------- 1. 配置模块（框架注释）----------------------
# 定义路径和参数
CSV_FOLDER = "Eff/"
S1P_FOLDER = "S1P/"
eff_folder_path = Path(CSV_FOLDER)
s1p_folder_path = Path(S1P_FOLDER)
# ---------------------- 2. CSV处理模块（框架注释）----------------------
def eff_bt_csv(eff_folder_path, writer):
    # 获取指定文件夹下所有CSV文件
    csv_files = sorted(eff_folder_path.glob('*.csv'))
    if csv_files:
        # 将字符串路径转换为 Path 对象
        csv_paths = [Path(csv_file) for csv_file in csv_files]
        # 读取第一个文件作为基础数据框
        base_df = pd.read_csv(str(csv_files[0]),skiprows=4, nrows=655,usecols=[1, 2],dtype={1: 'float64'})
        # 依次合并其他文件的第二列
        for file_path in csv_files[1:]:
            df = pd.read_csv(str(file_path),skiprows=4, nrows=655,usecols=[1, 2])
            base_df = pd.concat([base_df, df.iloc[:, [1]]], axis=1)  # 只合并第二列

        # 将第一列（索引为0的列）从MHZ转换为GHZ
        base_df.iloc[:, 0] = pd.to_numeric(base_df.iloc[:, 0], errors='coerce') / 1000  # MHZ除以1000得到GHZ

        # 2、将上面整理好的数据进行转置
        transposed_df = base_df.T
        frequency_row = transposed_df.iloc[0]  # 获取频率行（第一行）
        data_rows = transposed_df.iloc[1:]  # 获取除频率行外的数据
        data_rows.columns = frequency_row.values  # 使用频率值作为列名
        data_rows.columns.name = None  # 重置列名，确保唯一性

        # 3、将文件名按照"_"拆分成三个字符串：config、serial number、test case
        # 创建包含文件名拆分结果的DataFrame
        file_info_list = []
        for csv_file in csv_paths:
            # 提取文件名并分割列,例如: T0 2a TWa_PLJ25CH000S7001R_01_Baseline.csv
            filename = csv_file.stem  # 获取不包含扩展名的文件名
            parts = filename.split('_')
            if len(parts) >= 3:
                config = parts[0]  # config
                serial_number = parts[1]  # serial number
                test_case = '_'.join(parts[2:])  # test case (剩余部分)
            else:
                config, serial_number, test_case = filename, '', ''
            file_info_list.append([config, serial_number, test_case])

        # 创建文件信息DataFrame,指定列名
        file_info_df = pd.DataFrame(file_info_list, columns=['Config', 'Serial Number', 'Test Case'])

        # 重置两个DataFrame的索引，确保唯一性
        file_info_df_reset = file_info_df.reset_index(drop=True)
        data_rows_reset = data_rows.reset_index(drop=True)

        # 将文件信息添加到转置后的数据前面
        result_df = pd.concat([file_info_df_reset, data_rows_reset], axis=1)

        # 清除空列
        result_df = result_df.dropna(axis=1, how='all')  # 删除全部为空的列
        # 如果还有空字符串列，也可以进一步清理
        result_df = result_df.loc[:, (result_df != '').any(axis=0)]

        # 按照Config下的Test case分组，计算每个Test case的平均值和标准差
        df = result_df.copy()
        numeric_columns = df.columns[3:]  # 跳过前三列

        # 按Config和Test Case分组
        grouped = df.groupby(['Config', 'Test Case'])
        averages_list = []
        standard_list = []

        for (config_name, test_case), group in grouped:
            # 计算数值列的平均值和标准差
            stats = group[numeric_columns].agg(['mean', lambda x: x.std(ddof=0)])
            # 提取均值和标准差
            avg_values = stats.loc['mean']
            std_values = stats.loc['<lambda>'].round(4)

            # 创建平均值行数据
            avg_row = {
                'Config': config_name,
                'Serial Number': f"{config_name}_{test_case}_AVG",
                'Test Case': f"{config_name}_{test_case}_AVG"
            }
            # 将结果添加到列表
            for col in numeric_columns:
                avg_row[col] = avg_values[col]
            averages_list.append(avg_row)

            # 创建标准差行数据
            std_row = {
                'Config': config_name,
                'Serial Number': f"{config_name}_{test_case}_STD",
                'Test Case': f"{config_name}_{test_case}_STD"
            }
            for col in numeric_columns:
                std_row[col] = std_values[col]
            standard_list.append(std_row)

        # 转换为DataFrame
        avg_df = pd.DataFrame(averages_list)
        std_df = pd.DataFrame(standard_list)

        # 合并所有数据
        merged_df = pd.concat([df, avg_df, std_df], ignore_index=True)

        # 保存到文件
        merged_df.to_excel(writer, sheet_name="Eff_data", index=False)
    else:
        print("没有找到CSV文件")
# ---------------------- 3. .s1p处理模块（框架注释）----------------------
def eff_bt_s1p(s1p_folder_path,writer):
    s1p_files = sorted(s1p_folder_path.glob('*.s1p'))
    all_data = []                #初始化存储所有数据的列表
    # 存储所有数据的字典
    frequency_data = False
    for s1p_file in s1p_files:
        # 提取文件名并分割列,例如: MA4-REL-G_SX364XGQR3Q_01_BT baseline_MC.s1p
        file_name = s1p_file.name
        parts = file_name.split('_')
        if len(parts) >= 3:
            col1 = parts[0]
            col2 = parts[1]
            col3='_'.join(parts[2:4]).replace('.s1p','')
        else:
            col1,col2,col3 = file_name,'',''
        # 读取.s1p文件
        ntwk = rf.Network(s1p_file)
        # 提取数据（频率转GHz，S11转幅度dB）
        frequencies = ntwk.frequency.f / 1e9
        s11_db = ntwk.s_db[:, 0, 0]
        s11_db = np.round(s11_db, 4)
        # 添加到列表
        all_data.append([col1, col2, col3] + list(s11_db))
        # 转换为 DataFrame
        df = pd.DataFrame(all_data, columns=["Config", "Serial Number", "Test Case"] + [float(f) for f in frequencies])
        # 分组计算均值
        grouped = df.groupby(["Config","Test Case"])
        avg_rows = []
        for (config,test_case), group in grouped:
            avg_row = [config, f"{config}_{test_case}_AVG",f"{config}_{test_case}_AVG"] + list(group.iloc[:, 3:].mean().round(4))
            avg_rows.append(avg_row)
        # 合并原始数据和均值行
        final_df = pd.concat([df, pd.DataFrame(avg_rows, columns=df.columns)], ignore_index=True)
        final_df.to_excel(writer, sheet_name="S1p_data", index=False)
# ---------------------- 4. 计算公式处理模块（框架注释）----------------------
def eff_s1p_calculation(file_path):
    """
    从output.xlsx中读取Eff_data和S1p_data工作表，进行公式计算并输出结果
    Args:
        file_path (str): Excel文件路径
    """
    # 读取Excel文件中的两个工作表
    with pd.ExcelFile(file_path) as excel_file:
        df = pd.read_excel(excel_file, sheet_name="Eff_data")
        df1 = pd.read_excel(excel_file, sheet_name="S1p_data")

    # 过滤掉均值和标准差行
    eff_data = df[~df['Serial Number'].str.contains('AVG|STD', case=False, na=False)]
    s1p_data = df1[~df1['Serial Number'].str.contains('AVG|STD', case=False, na=False)]

    # 获取共同频率列，保持原始顺序
    eff_freq_cols = eff_data.columns[3:].tolist()
    s1p_freq_cols = s1p_data.columns[3:].tolist()

    common_freq_cols = [col for col in eff_freq_cols if col in s1p_freq_cols]
    # 确保两个表格有相同的Serial Number，保持原始顺序
    common_serials = list(set(eff_data['Serial Number']) & set(s1p_data['Serial Number']))
    eff_data = eff_data[eff_data['Serial Number'].isin(common_serials)]
    s1p_data = s1p_data[s1p_data['Serial Number'].isin(common_serials)]
    # 创建基础DataFrame，保持原始结构
    base_df = eff_data.iloc[:, :3].copy()
    # 准备所有要合并的列
    columns_dict = {}
    for freq in common_freq_cols:
        # 从两个表格中提取对应频率的数据
        eff_values = eff_data[freq].astype(float)
        s1p_values = s1p_data[freq].astype(float)

        # 应用公式计算
        results = []
        for A, B in zip(eff_values, s1p_values):
            try:
                # 计算内部值
                inner_value = 1 - np.abs(10 ** (B / 20)) ** 2
                # 确保log10的参数为正数
                if inner_value <= 0:
                    result = A  # 如果计算无效，使用原始值
                else:
                    result = A + (-10 * np.log10(inner_value))
                # 保留4位小数
                result = round(result, 4)
            except:
                # 如果出现任何错误，使用原始值
                result = round(A, 4)
            results.append(result)

        # 将计算结果添加到字典中
        columns_dict[freq] = results
    # 一次性创建所有新列
    new_columns_df = pd.DataFrame(columns_dict)
    return pd.concat([base_df, new_columns_df], axis=1)
# ---------------------- 5. 合并输出模块（框架注释）----------------------
def main():
    # 初始化 ExcelWriter
    with pd.ExcelWriter("output.xlsx", mode='w') as writer:
        eff_bt_csv(eff_folder_path, writer)
        eff_bt_s1p(s1p_folder_path, writer)
    # 计算并保存公式数据
    paired_data = eff_s1p_calculation("output.xlsx")
    with pd.ExcelWriter("output.xlsx", mode='a') as writer:
        paired_data.to_excel(writer, sheet_name="Com_data", index=False)
    print("Eff_data+S1p_data+Com_data数据合并完成！")
if __name__ == '__main__':
    main()
